//! tree: JSON as values in the memory of one step. A text with no escape stays where it came in, and what is not there reads as nothing.
use crate::List;
use bumpalo::Bump;
use serde::de::{DeserializeSeed, Deserializer, Error, MapAccess, SeqAccess, Visitor};
use serde_json::Deserializer as Json;
use std::fmt;

#[derive(Clone, Copy, Debug, Default)]
pub(crate) enum Tree<'a> {
  #[default]
  Nothing,
  Yes(bool),
  Number(f64),
  Text(&'a str),
  List(&'a [Self]),
  Table(&'a [(&'a str, Self)]),
}

type Got<'a, E> = Result<Tree<'a>, E>;

impl<'a> Tree<'a> {
  pub(crate) fn of(json: &'a str, arena: &'a Bump) -> serde_json::Result<Self> {
    let mut from = Json::from_str(json);
    let tree = Within(arena).deserialize(&mut from)?;
    from.end().map(|()| tree)
  }

  pub(crate) fn at(self, at: usize) -> Self {
    self.list().get(at).copied().unwrap_or_default()
  }

  pub(crate) fn get(self, name: &str) -> Self {
    self.table().iter().find(|(key, _)| *key == name).map_or_default(|(_, value)| *value)
  }

  pub(crate) fn list(self) -> &'a [Self] {
    if let Self::List(list) = self { list } else { &[] }
  }

  pub(crate) fn table(self) -> &'a [(&'a str, Self)] {
    if let Self::Table(table) = self { table } else { &[] }
  }

  pub(crate) fn text(self) -> &'a str {
    if let Self::Text(text) = self { text } else { "" }
  }

  pub(crate) fn yes(self) -> bool {
    matches!(self, Self::Yes(true))
  }

  #[expect(clippy::cast_possible_truncation, clippy::cast_sign_loss, reason = "a size is small, and one below zero is none")]
  pub(crate) fn size(self) -> usize {
    if let Self::Number(size) = self { size as usize } else { 0 }
  }
}

#[derive(Clone, Copy)]
struct Within<'a>(&'a Bump);

impl<'a> DeserializeSeed<'a> for Within<'a> {
  type Value = Tree<'a>;

  fn deserialize<D: Deserializer<'a>>(self, from: D) -> Got<'a, D::Error> {
    from.deserialize_any(self)
  }
}

#[expect(clippy::cast_precision_loss, reason = "a number of a widget is far below 2^53")]
impl<'a> Visitor<'a> for Within<'a> {
  type Value = Tree<'a>;

  fn expecting(&self, to: &mut fmt::Formatter) -> fmt::Result { to.write_str("JSON") }
  fn visit_unit<E: Error>(self) -> Got<'a, E> { Ok(Tree::Nothing) }
  fn visit_bool<E: Error>(self, yes: bool) -> Got<'a, E> { Ok(Tree::Yes(yes)) }
  fn visit_f64<E: Error>(self, number: f64) -> Got<'a, E> { Ok(Tree::Number(number)) }
  fn visit_u64<E: Error>(self, number: u64) -> Got<'a, E> { Ok(Tree::Number(number as f64)) }
  fn visit_i64<E: Error>(self, number: i64) -> Got<'a, E> { Ok(Tree::Number(number as f64)) }
  fn visit_borrowed_str<E: Error>(self, text: &'a str) -> Got<'a, E> { Ok(Tree::Text(text)) }
  fn visit_str<E: Error>(self, text: &str) -> Got<'a, E> { Ok(Tree::Text(self.0.alloc_str(text))) }

  fn visit_seq<A: SeqAccess<'a>>(self, mut from: A) -> Got<'a, A::Error> {
    let mut list = List::new_in(self.0);
    while let Some(one) = from.next_element_seed(self)? {
      list.push(one);
    }
    Ok(Tree::List(list.into_bump_slice()))
  }

  fn visit_map<A: MapAccess<'a>>(self, mut from: A) -> Got<'a, A::Error> {
    let mut table = List::new_in(self.0);
    while let Some(key) = from.next_key_seed(self)? {
      table.push((key.text(), from.next_value_seed(self)?));
    }
    Ok(Tree::Table(table.into_bump_slice()))
  }
}
