import SwiftUI

/// The talk as he sees it: what was said, who has the word, and what a tap does.
@Observable final class Call {
  static let shared = Call()

  enum State { case off, opening, listening, hearing, writing, thinking, speaking, muted, paused, lost, stuck }
  struct Row: Identifiable {
    enum Kind { case you, held, draft, furb, note, error, beside }
    let id = UUID()
    var kind: Kind, text: String
    /// The letters at the end that he did not hear, since he spoke over them.
    var unheard = 0
  }

  let line = Line(), audio = Audio()
  private(set) var rows: [Row] = []
  private(set) var life = ""
  private(set) var down = false
  private(set) var level = 0.0
  private(set) var voices = ["Marie"]
  private(set) var muted = false
  var voice = UserDefaults.standard.string(forKey: "voice") ?? "Marie" {
    didSet {
      guard voice != oldValue else { return }
      UserDefaults.standard.set(voice, forKey: "voice")
      if !told { line.tell(["voice": voice]) }
      Task { await learns() }
    }
  }
  var onlyMe = true { didSet { if onlyMe != oldValue, !told { line.tell(["all": !onlyMe]) } } }

  private var ready = false
  private var on = false
  private var paused = ""
  private var hearing = false
  private var writing = false
  private var asked = false
  private var stuck = false
  // Whether the server itself just said it
  @ObservationIgnored private var told = false
  @ObservationIgnored private var rate = 24000.0
  @ObservationIgnored private var shown: [Int: UUID] = [:]
  @ObservationIgnored private var before: [[Int16]] = []
  @ObservationIgnored private var hang = 0
  @ObservationIgnored private var index = 0
  @ObservationIgnored private var owes = false
  @ObservationIgnored private var waits = 0
  @ObservationIgnored private var typed = Date.distantPast
  @ObservationIgnored private var lostTold = false
  @ObservationIgnored private var lostSaid = Date.distantPast
  @ObservationIgnored private var away = 0.0
  @ObservationIgnored private var phrases: [String: Phrase] = [:]
  @ObservationIgnored private var typing: URL?

  private struct Phrase: Codable { let rate: Double, packets: [Data] }

  init() {
    line.hears = { [weak self] in self?.takes($0) }
    line.sounds = { [weak self] data in
      guard let self, on else { return }
      writing = false
      audio.play(Sound.unpack(data), rate: rate)
    }
    line.taken = { [weak self] in self?.stop("The call goes on in another window.") }
    line.left = { [weak self] in self.flatMap { $0.on ? $0.audio.left : nil } }
    audio.hears = { [weak self] in self?.heard($0, $1) }
    audio.taken = { [weak self] in self?.pause() }
    line.dial()  // what an earlier run could not send
    Task { [weak self] in
      await self?.learns()
      while let self {
        network()
        try? await Task.sleep(for: .seconds(1))
      }
    }
  }

  var state: State {
    if !on { return .off }
    if !ready { return .opening }
    if !paused.isEmpty { return .paused }
    if audio.plays, !hearing { return .speaking }
    if muted { return .muted }
    if !line.on { return line.lost ? .lost : .opening }
    if hearing, !writing { return .hearing }
    if stuck { return .stuck }
    if writing { return .writing }
    return asked ? .thinking : .listening
  }

  var words: String {
    switch state {
    case .off: line.queue.isEmpty ? "Tap to talk" : "Sending what you said"
    case .opening: ready ? "Connecting" : "Asking for the microphone"
    case .listening: "Listening"
    case .hearing: "Hearing you"
    case .writing: "Heard you"
    case .thinking: waits > 0 ? "It waits for furb" : "furb is thinking"
    case .speaking: "Speaking"
    case .muted: "Muted"
    case .paused: "Paused"
    case .lost: line.network ? "Your Mac does not answer" : "No connection"
    case .stuck: "furb gives no sign"
    }
  }

  /// One line more: what he can do now, or what goes on.
  var more: String {
    let kept = Int(Double(line.queue.count { $0.kind != .event } * Sound.frame) / Sound.hears)
    let wait = kept > 1 ? " \(kept) s of it wait on this phone.\(line.full ? " It cannot store them, so leave the app open." : "")" : ""
    return switch state {
    case .paused: paused
    case .lost: "Keep talking. I record it, and send it when \(line.network ? "it answers" : "the connection is back").\(wait)"
    case .hearing: "Tap when you are done, or just stop"
    case .speaking: "Speak or tap to stop it"
    case .off where !line.queue.isEmpty: "It goes to furb as soon as there is a connection.\(wait)"
    default: life
    }
  }

  // What he does.

  func tap() {
    switch state {
    case .off: Task { await start() }
    case .paused: Task { await goOn() }
    case .speaking:
      audio.cut()
      line.tell(["stop": true])
    case .muted: mute()
    case .hearing, .writing:
      rest()
      line.tell(["done": true])
    default: break
    }
  }

  func start() async {
    guard !on else { return }
    on = true
    do { try await audio.start() } catch { return stop(error.localizedDescription) }
    guard on else { return audio.stop() }  // he ended it while the phone asked
    ready = true
    UIApplication.shared.isIdleTimerDisabled = true
    line.calls = true
    line.hang()
    line.dial()
    cue(.listen)
  }

  func stop(_ why: String = "") {
    rest()
    if ready, paused.isEmpty {
      audio.cut()
      audio.hold(false)
      cue(.end)
      Task {
        try? await Task.sleep(for: .milliseconds(500))
        if !on { audio.stop() }
      }
    } else {
      audio.stop()
    }
    (on, ready, paused, hearing, writing, asked, stuck, muted) = (false, false, "", false, false, false, false, false)
    lostTold = false
    drafts(nil)
    UIApplication.shared.isIdleTimerDisabled = false
    line.calls = false
    line.hang()
    line.keep()
    if why.isEmpty { line.dial() } else { rows.append(Row(kind: .error, text: why)) }
  }

  func mute() {
    muted.toggle()
    if muted { rest(); audio.still() } else { cue(.listen) }
  }

  /// He says that it was he, and no other person beside him.
  func mine(_ row: Row) {
    rows.removeAll { $0.id == row.id }
    line.tell(["mine": row.text])
  }

  /// A phone call or another app takes the sound. Only his tap opens it again, since what he says then can be for others.
  private func pause() {
    guard on, ready, paused.isEmpty else { return }
    paused = "A phone call or another app took the sound. I hear nothing until you tap."
    rest()
    before = []
    audio.stop()
  }

  private func goOn() async {
    do {
      try await audio.start()
      (paused, muted, hearing) = ("", false, false)
      cue(.listen)
    } catch { paused = "The phone does not give the microphone back yet. End the other call, then tap." }
  }

  // What the microphone hears. Only speech is kept, with a little of what stood before it, and enough quiet after it for the server to hear its end.

  private func heard(_ pcm: [Int16], _ peak: Double) {
    guard ready, paused.isEmpty, !muted else { return }
    level = [.hearing, .listening].contains(state) ? min(1, peak * (hearing ? 1.6 : 0.8)) : 0
    hang = peak > 0.02 ? 12 : hang - 1
    guard hang > 0 else {
      before = (before + [pcm]).suffix(4)
      return
    }
    for one in before + [pcm] {
      line.put(.sound, Sound.pack(one, index: &index))
      if line.lost { away += Double(Sound.frame) / Sound.hears }
    }
    before = []
  }

  /// The model ends a turn only after some quiet, which a closed microphone does not send.
  private func rest() {
    if hang > 0 { for _ in 0..<10 { line.put(.sound, Sound.pack(Array(repeating: 0, count: Sound.frame), index: &index)) } }
    hang = 0
  }

  // What the server says.

  private func takes(_ event: Event) {
    let text = event.text ?? ""
    switch event.kind {
    case "ready":
      told = true
      voices = event.voices ?? voices
      onlyMe = !(event.all ?? false)
      told = false
      life = ""
      if lostTold { lostTold = false; cue(.back); if lostSaid.timeIntervalSinceNow > -600 { say("back") } }
      if away > 0.5 { rows.append(Row(kind: .note, text: "Sent the \(Int(away.rounded())) s that you said with no connection.")) }
      away = 0
      if phrases.isEmpty { Task { await learns() } }
    case "life":
      // He can ask for another one by speaking. One that he picked here and that is still on its way stays.
      if let now = event.voice, !line.queue.contains(where: { $0.kind == .event }) {
        told = true
        voice = now
        told = false
      }
      down = event.down != nil
      let works = event.works == true && !down
      life = event.down.map { "furb is away: \($0)" } ?? (works ? event.why ?? "furb is working" : "")
      waits = event.waits ?? 0
      if waits > 0 { life += (life.isEmpty ? "" : ". ") + "Messages that wait for it: \(waits)" }
      let owed = event.owes == true && !down
      if owes, !owed { asked = false }  // a message can end with no word to him
      owes = owed
    case "works": works(event.owes == true)
    case "late": cue(.late)
    case "stuck": stuck = true; cue(.late)
    case "item": rate = event.rate ?? rate
    case "hears": (hearing, writing) = (true, false); audio.hold(true); drafts("")
    case "writes": writing = true
    case "words": drafts(text)
    case "goes": (hearing, writing) = (false, false); audio.hold(false); if draft?.text.isEmpty == true { drafts(nil) }
    case "cut":
      audio.cut()
      (hearing, writing) = (false, true)
      audio.hold(false)
      if let left = event.left, let id = event.n.flatMap({ shown[$0] }), let at = rows.firstIndex(where: { $0.id == id }) { rows[at].unheard = left }
    case "sent": (asked, stuck, writing) = (true, false, false); drafts(nil); rows.append(Row(kind: .you, text: text)); cue(.taken)
    case "waits": (asked, writing) = (true, false); drafts(nil); waits = max(waits, 1); rows.append(Row(kind: .held, text: text))
    case "furb":
      (asked, stuck) = (false, false)
      guard let n = event.n, shown[n] == nil else { return }  // another server tells again what he did not hear to its end
      rows.append(Row(kind: .furb, text: text))
      shown[n] = rows.last?.id
    case "beside": rows.append(Row(kind: .beside, text: text))
    case "error": writing = hearing; rows.append(Row(kind: .error, text: text))
    default: break
    }
  }

  private var draft: Row? { rows.last { $0.kind == .draft } }

  /// His words stand on the screen while he still speaks: first that he is heard, then each piece as it is written down.
  private func drafts(_ text: String?) {
    let old = draft?.text ?? ""
    rows.removeAll { $0.kind == .draft }
    if let text { rows.append(Row(kind: .draft, text: [old, text].filter { !$0.isEmpty }.joined(separator: " "))) }
  }

  // The sounds.

  private static let runs = [(0, 2.4), (1.85, 3.2), (3.75, 5.95), (5.95, 8.55), (6.65, 8.35)], taps = [(1.85, 2.45), (2.45, 3.15), (3.75, 4.4), (8.85, 9.6)]

  /// The server just heard from furb that it works for him. While he waits for an answer a run of keys comes at each such word, else now and then.
  private func works(_ owed: Bool) {
    asked = asked || owed
    stuck = false
    guard let typing, ready, paused.isEmpty, !muted, !hearing, !writing, owed || typed.timeIntervalSinceNow < -10, let run = (owed ? Self.runs : Self.taps).randomElement() else { return }
    audio.types(typing, from: run.0, to: run.1, loud: owed ? 0.5 : 0.25)
    typed = .now
  }

  /// What he must know with his eyes elsewhere. Two notes that rise begin something, two that fall end it, two alike say that something is missing.
  enum Cue: CaseIterable {
    case listen, taken, late, lost, back, end

    var notes: [(at: Double, hertz: Double)] {
      switch self {
      case .listen: [(0, 587), (0.1, 880)]
      case .taken: [(0, 784)]
      case .late: [(0, 523), (0.17, 392)]
      case .lost: [(0, 330), (0.2, 330)]
      case .back: [(0, 440), (0.1, 659)]
      case .end: [(0, 880), (0.1, 587)]
      }
    }

    var means: String {
      switch self {
      case .listen: "I listen"
      case .taken: "Your words are on their way"
      case .late: "The answer takes long"
      case .lost: "No connection. I keep what you say"
      case .back: "The connection is back"
      case .end: "The call is over"
      }
    }
  }

  func cue(_ one: Cue) {
    guard paused.isEmpty, !audio.plays else { return }
    let rate = 24000.0, loud = one == .taken ? 0.08 : 0.16
    var pcm = [Float](repeating: 0, count: Int(rate * (one.notes.last!.at + 0.19)))
    for (from, tone) in one.notes {
      for n in 0..<Int(rate * 0.19) where Int(from * rate) + n < pcm.count {
        let at = Double(n) / rate
        pcm[Int(from * rate) + n] += Float(loud * sin(2 * .pi * tone * at) * min(1, at * 100) * exp(-at * 20))
      }
    }
    audio.play(pcm, rate: rate)
  }

  private func say(_ name: String) {
    guard paused.isEmpty, let one = phrases[name] else { return }
    for packet in one.packets { audio.play(Sound.unpack(packet), rate: one.rate) }
  }

  /// He may not look at the phone, so he hears that the connection is gone. The sentence tells it once in ten minutes, and else the sound says it all.
  private func network() {
    guard ready, let since = line.since, !lostTold, Date.now.timeIntervalSince(since) > (line.renews ? 30 : 4), hang <= 0 else { return }
    lostTold = true
    hearing = false
    audio.hold(false)
    cue(.lost)
    if lostSaid.timeIntervalSinceNow < -600 {
      say(line.network ? "down" : "lost")
      lostSaid = .now
    }
  }

  /// The sound of keys and the few sentences for a lost connection stay on the phone, so they sound with no network too.
  func learns() async {
    let kept = URL.cachesDirectory.appending(path: "phrases.json"), keys = URL.cachesDirectory.appending(path: "typing.m4a")
    func brought(_ path: String) async -> Data? {
      guard let url = Line.address?.appending(path: path), let (data, answer) = try? await URLSession.shared.data(from: url), (answer as? HTTPURLResponse)?.statusCode == 200 else { return nil }
      return data
    }
    if !FileManager.default.fileExists(atPath: keys.path), let data = await brought("typing.m4a") { try? data.write(to: keys) }
    if FileManager.default.fileExists(atPath: keys.path) { typing = keys }
    if let data = await brought("phrases/\(voice)") { try? data.write(to: kept) }
    if let data = try? Data(contentsOf: kept), let found = try? JSONDecoder().decode([String: Phrase].self, from: data) { phrases = found }
  }
}
