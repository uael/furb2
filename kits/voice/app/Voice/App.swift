import AppIntents
import SwiftUI

@main struct VoiceApp: App {
  @Environment(\.scenePhase) private var phase

  var body: some Scene {
    WindowGroup { Talk(call: .shared) }
      .onChange(of: phase) {
        if phase == .active { Call.shared.line.dial() } else { Call.shared.line.keep() }
      }
  }
}

/// The button on the side of the phone, Siri and a shortcut begin a call with it.
struct StartTalk: AppIntent {
  static let title: LocalizedStringResource = "Talk with furb"
  static let supportedModes: IntentModes = .foreground

  @MainActor func perform() async throws -> some IntentResult {
    await Call.shared.start()
    return .result()
  }
}

struct Shortcuts: AppShortcutsProvider {
  static var appShortcuts: [AppShortcut] {
    AppShortcut(intent: StartTalk(), phrases: ["Talk with \(.applicationName)"], shortTitle: "Talk", systemImageName: "waveform")
  }
}

extension Color {
  init(light: Int, dark: Int) {
    self.init(uiColor: UIColor { @Sendable one in  // SwiftUI resolves it on a thread of its own
      let hex = one.userInterfaceStyle == .dark ? dark : light
      return UIColor(red: CGFloat(hex >> 16) / 255, green: CGFloat(hex >> 8 & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: 1)
    })
  }
  static let live = Color(light: 0xb3401f, dark: 0xf08a62), bad = Color(light: 0xa3182b, dark: 0xff8b98), good = Color(light: 0x2c7a4b, dark: 0x6cc490)
  static let paper = Color(light: 0xf7f5f1, dark: 0x161513), card = Color(light: 0xffffff, dark: 0x24221f)
}

struct Talk: View {
  @Bindable var call: Call
  @State private var sets = false
  @AppStorage("address") private var address = ""

  var body: some View {
    NavigationStack {
      ScrollView {
        LazyVStack(alignment: .leading, spacing: 18) {
          ForEach(call.rows) { Said(row: $0, call: call) }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 12)
      }
      .defaultScrollAnchor(.bottom)
      .scrollEdgeEffectStyle(.soft, for: .all)
      .background(Color.paper)
      .overlay { if call.rows.isEmpty, address.isEmpty { Text("Type /voice in furb, then put the address that it shows into the settings.").foregroundStyle(.secondary).multilineTextAlignment(.center).padding(40) } }
      .safeAreaBar(edge: .bottom) { Controls(call: call) }
      .toolbar {
        ToolbarItem(placement: .topBarLeading) { Link(call: call) }.sharedBackgroundVisibility(.hidden)
        ToolbarItem(placement: .topBarTrailing) { Button("Voice and sounds", systemImage: "slider.horizontal.3") { sets = true } }
      }
      .sheet(isPresented: $sets) { Settings(call: call, address: $address) }
      .task { if address.isEmpty { sets = true } else if UserDefaults.standard.bool(forKey: "talks") { await call.start() } }
    }
    .tint(.live)
  }
}

/// Whether the line to furb stands.
struct Link: View {
  let call: Call

  var body: some View {
    let (words, color): (String, Color) = call.line.on ? (call.down ? "furb is away" : "Connected", call.down ? .bad : .good)
      : call.state == .off ? ("Not connected", .secondary) : call.line.lost ? ("Trying again", .bad) : ("Connecting", .secondary)
    HStack(spacing: 8) {
      Circle().fill(color).frame(width: 8, height: 8)
      Text(words).font(.subheadline).foregroundStyle(call.line.lost && call.state != .off ? AnyShapeStyle(Color.bad) : AnyShapeStyle(.secondary)).fixedSize()
    }
    .padding(.leading, 8)
  }
}

struct Said: View {
  let row: Call.Row, call: Call

  var body: some View {
    switch row.kind {
    case .you, .draft, .held:
      VStack(alignment: .leading, spacing: 2) {
        if row.kind == .draft, row.text.isEmpty {
          Image(systemName: "ellipsis").symbolEffect(.variableColor.iterative).foregroundStyle(.secondary)
        } else {
          Text(row.text).foregroundStyle(row.kind == .draft ? .secondary : .primary)
        }
        if row.kind == .held { Text("waits for furb").font(.footnote).foregroundStyle(.secondary) }
      }
      .padding(.horizontal, 14)
      .padding(.vertical, 10)
      .background(Color.card, in: .rect(cornerRadii: .init(topLeading: 20, bottomLeading: 20, bottomTrailing: 6, topTrailing: 20)))
      .frame(maxWidth: .infinity, alignment: .trailing)
      .padding(.leading, 48)
    case .furb:
      let heard = row.text.count - min(row.unheard, row.text.count)
      Text("\(Text(row.text.prefix(heard)))\(Text(row.text.dropFirst(heard)).foregroundStyle(.secondary))").font(.title3).textSelection(.enabled)
    case .note, .error:
      Text(row.text).font(.subheadline).foregroundStyle(row.kind == .error ? AnyShapeStyle(Color.bad) : AnyShapeStyle(.secondary)).multilineTextAlignment(.center).frame(maxWidth: .infinity)
    case .beside:
      VStack(alignment: .leading, spacing: 0) {
        Text("Beside you: \(row.text)").font(.subheadline).foregroundStyle(.secondary)
        Button("That was me") { call.mine(row) }.font(.subheadline.weight(.semibold)).frame(minHeight: 44)
      }
    }
  }
}

struct Controls: View {
  let call: Call

  var body: some View {
    let state = call.state
    VStack(spacing: 6) {
      GlassEffectContainer(spacing: 28) {
        HStack(spacing: 28) {
          if state != .off {
            Button(call.muted ? "Unmute" : "Mute", systemImage: call.muted ? "mic.slash.fill" : "mic") { call.mute() }
              .foregroundStyle(call.muted ? Color.live : .primary).modifier(Small())
          }
          Button { call.tap() } label: { Orb(state: state, level: state == .speaking ? call.audio.level : call.level) }
            .buttonStyle(.plain)
            .accessibilityLabel(state == .off ? "Start" : state == .speaking ? "Stop the voice" : state == .hearing ? "I am done" : call.words)
          if state != .off {
            Button("End the call", systemImage: "xmark") { call.stop() }.foregroundStyle(Color.bad).modifier(Small())
          }
        }
      }
      Text(call.words).font(.title3.weight(.semibold)).contentTransition(.opacity)
      Text(call.more).font(.subheadline).foregroundStyle(.secondary).multilineTextAlignment(.center).frame(minHeight: 40, alignment: .top)
    }
    .padding(.horizontal, 20)
    .padding(.top, 12)
    .animation(.smooth(duration: 0.3), value: state)
    .sensoryFeedback(.impact(weight: .light), trigger: state) { _, now in now == .listening || now == .writing }
  }
}

struct Small: ViewModifier {
  func body(content: Content) -> some View {
    content.labelStyle(.iconOnly).font(.title3).frame(width: 58, height: 58).contentShape(.circle).glassEffect(.regular.interactive(), in: .circle)
  }
}

/// One round thing says who has the word: he in the warm color, furb in the color of its text. It moves with the voice that sounds.
struct Orb: View {
  let state: Call.State, level: Double
  @Environment(\.accessibilityReduceMotion) private var calm

  private var tone: Color {
    switch state {
    case .speaking: .primary
    case .muted, .paused: .gray
    case .lost, .stuck: .bad
    default: .live
    }
  }

  private var sign: String? {
    switch state {
    case .off: "mic.fill"
    case .paused: "play.fill"
    case .speaking: "stop.fill"
    case .muted: "mic.slash.fill"
    default: nil
    }
  }

  var body: some View {
    let busy = [.opening, .writing, .thinking].contains(state)
    ZStack {
      Circle().fill(tone.opacity(0.16)).scaleEffect(0.86 + 0.34 * level)
      Circle().fill(RadialGradient(colors: [tone.mix(with: .white, by: 0.42), tone, tone.mix(with: .black, by: 0.14)], center: .init(x: 0.32, y: 0.26), startRadius: 0, endRadius: 76))
        .padding(16).scaleEffect(busy ? 0.8 : 0.94 + 0.12 * level)
      if busy {
        TimelineView(.animation(paused: calm)) { time in
          Circle().trim(from: 0.3, to: 1).stroke(AngularGradient(colors: [tone.opacity(0), tone], center: .center, startAngle: .degrees(108), endAngle: .degrees(360)), style: .init(lineWidth: 4, lineCap: .round))
            .padding(8).rotationEffect(.degrees(time.date.timeIntervalSinceReferenceDate.remainder(dividingBy: 1.1) / 1.1 * 360))
        }
      }
      if let sign { Image(systemName: sign).font(.system(size: 28)).foregroundStyle(state == .speaking ? Color.paper : .white) }
    }
    .frame(width: 124, height: 124)
    .contentShape(.circle)
    .animation(.linear(duration: 0.12), value: level)
  }
}

struct Settings: View {
  @Bindable var call: Call
  @Binding var address: String
  @Environment(\.dismiss) private var dismiss

  var body: some View {
    NavigationStack {
      Form {
        Section {
          TextField("https://my-mac.example.ts.net:7790", text: $address).keyboardType(.URL).textInputAutocapitalization(.never).autocorrectionDisabled()
        } header: { Text("Address") } footer: { Text("/voice in furb shows it.") }
        Section {
          Picker("Voice", selection: $call.voice) { ForEach(call.voices, id: \.self) { Text($0) } }
          Toggle("Hear only me", isOn: $call.onlyMe)
        }
        Section("What the sounds mean") {
          ForEach(Call.Cue.allCases, id: \.self) { one in
            LabeledContent(one.means) { Button("Hear") { call.cue(one) }.disabled(call.state == .off) }
          }
        }
      }
      .navigationTitle("Voice and sounds")
      .navigationBarTitleDisplayMode(.inline)
      .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done", systemImage: "checkmark") { dismiss() } } }
    }
    .presentationDetents([.medium, .large])
    .onDisappear { Task { await call.learns() } }
  }
}
