//! tree: JSON as values in an arena. A text with no escape stays where it came in, and what is not there reads as nothing.
use crate::arena::{Arena, List};
use serde::de::{DeserializeSeed, Deserializer, Error, MapAccess, SeqAccess, Visitor};
use serde_json::{Deserializer as Json, Result, value::RawValue};
use std::{fmt, result};

#[derive(Clone, Copy, Debug)]
pub(crate) enum Tree<'a> {
  Nothing,
  Yes(bool),
  Number(f64),
  Text(&'a str),
  List(&'a [Self]),
  Table(&'a [(&'a str, Self)]),
}

impl<'a> Tree<'a> {
  pub(crate) fn of(json: &'a str, arena: Arena<'a>) -> Result<Self> {
    let mut from = Json::from_str(json);
    let tree = Within(arena).deserialize(&mut from)?;
    from.end().map(|()| tree)
  }

  pub(crate) fn at(self, at: usize) -> Self {
    self.list().get(at).copied().unwrap_or(Self::Nothing)
  }

  pub(crate) fn get(self, name: &str) -> Self {
    self.table().iter().find(|(key, _)| *key == name).map_or(Self::Nothing, |(_, value)| *value)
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

/// Each element of a list, as its text stands.
pub(crate) fn each<'a>(json: &'a str, arena: Arena<'a>) -> Result<List<'a, &'a str>> {
  Json::from_str(json).deserialize_seq(Each(arena))
}

struct Each<'a>(Arena<'a>);

impl<'a> Visitor<'a> for Each<'a> {
  type Value = List<'a, &'a str>;

  fn expecting(&self, to: &mut fmt::Formatter) -> fmt::Result {
    to.write_str("a list")
  }

  fn visit_seq<A: SeqAccess<'a>>(self, mut from: A) -> result::Result<Self::Value, A::Error> {
    let mut list = self.0.list();
    while let Some(one) = from.next_element::<&RawValue>()? {
      list.push(one.get());
    }
    Ok(list)
  }
}

#[derive(Clone, Copy)]
struct Within<'a>(Arena<'a>);

impl<'a> DeserializeSeed<'a> for Within<'a> {
  type Value = Tree<'a>;

  fn deserialize<D: Deserializer<'a>>(self, from: D) -> result::Result<Tree<'a>, D::Error> {
    from.deserialize_any(self)
  }
}

impl<'a> Visitor<'a> for Within<'a> {
  type Value = Tree<'a>;

  fn expecting(&self, to: &mut fmt::Formatter) -> fmt::Result {
    to.write_str("JSON")
  }

  fn visit_unit<E: Error>(self) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Nothing)
  }

  fn visit_bool<E: Error>(self, yes: bool) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Yes(yes))
  }

  fn visit_f64<E: Error>(self, number: f64) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Number(number))
  }

  #[expect(clippy::cast_precision_loss, reason = "a number of a part is far below 2^53")]
  fn visit_u64<E: Error>(self, number: u64) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Number(number as f64))
  }

  #[expect(clippy::cast_precision_loss, reason = "a number of a part is far below 2^53")]
  fn visit_i64<E: Error>(self, number: i64) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Number(number as f64))
  }

  fn visit_borrowed_str<E: Error>(self, text: &'a str) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Text(text))
  }

  fn visit_str<E: Error>(self, text: &str) -> result::Result<Tree<'a>, E> {
    Ok(Tree::Text(self.0.copy(text)))
  }

  fn visit_seq<A: SeqAccess<'a>>(self, mut from: A) -> result::Result<Tree<'a>, A::Error> {
    let mut list = self.0.list();
    while let Some(one) = from.next_element_seed(self)? {
      list.push(one);
    }
    Ok(Tree::List(list.leak()))
  }

  fn visit_map<A: MapAccess<'a>>(self, mut from: A) -> result::Result<Tree<'a>, A::Error> {
    let mut table = self.0.list();
    while let Some(key) = from.next_key_seed(self)? {
      table.push((key.text(), from.next_value_seed(self)?));
    }
    Ok(Tree::Table(table.leak()))
  }
}
