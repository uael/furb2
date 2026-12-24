import AVFoundation

/// The microphone and the loudspeaker. Voice processing takes the voice of furb out of what the microphone hears.
@Observable final class Audio {
  enum Trouble: LocalizedError {
    case refused, silent
    var errorDescription: String? {
      switch self {
      case .refused: "The microphone is refused. Allow it for this app in Settings, then tap again."
      case .silent: "The phone gives no microphone. End the call elsewhere, then tap."
      }
    }
  }

  /// How loud the voice is at this moment, for what moves with it.
  private(set) var level = 0.0
  /// Whether a sound of furb plays or waits to play.
  private(set) var plays = false

  @ObservationIgnored var hears: ([Int16], Double) -> Void = { _, _ in }
  /// Another app or a phone call took the sound.
  @ObservationIgnored var taken: () -> Void = {}

  @ObservationIgnored private var engine = AVAudioEngine()
  @ObservationIgnored private var players: [Double: AVAudioPlayerNode] = [:]
  @ObservationIgnored private var waiting: [Int: (seconds: Double, loud: Double)] = [:]
  @ObservationIgnored private var order: [Int] = []
  @ObservationIgnored private var count = 0
  @ObservationIgnored private var began = Date.now
  @ObservationIgnored private var held = false
  @ObservationIgnored private var typing: AVAudioFile?
  @ObservationIgnored private var soft: AVAudioPlayerNode?
  @ObservationIgnored private var reader: Task<Void, Never>?
  @ObservationIgnored private var watches: [Task<Void, Never>] = []

  /// The seconds of sound that he has not heard yet.
  var left: Double {
    let all = waiting.values.reduce(0) { $0 + $1.seconds }
    guard let first = order.first, let one = waiting[first], !held else { return all }
    return max(0, all - min(one.seconds, Date.now.timeIntervalSince(began)))
  }

  func start() async throws {
    let session = AVAudioSession.sharedInstance(), file = UserDefaults.standard.string(forKey: "sound")  // a file in the place of the microphone, for a test
    if file == nil {
      guard await AVAudioApplication.requestRecordPermission() else { throw Trouble.refused }
      try session.setCategory(.playAndRecord, mode: .voiceChat, options: [.defaultToSpeaker, .allowBluetoothHFP])
    } else {
      try session.setCategory(.playback)
    }
    try session.setActive(true)
    engine = AVAudioEngine()
    players = [:]
    soft = nil
    held = false
    _ = player(24000)
    if let file { try reads(file) } else { try listens() }
    engine.prepare()
    try engine.start()
    watch()
  }

  func stop() {
    reader?.cancel()
    watches.forEach { $0.cancel() }
    watches = []
    cut()
    engine.inputNode.removeTap(onBus: 0)
    engine.stop()
    try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
  }

  /// One player for each rate, since a player keeps the format with which it is connected.
  private func player(_ rate: Double) -> AVAudioPlayerNode {
    if let one = players[rate] { return one }
    let one = AVAudioPlayerNode()
    engine.attach(one)
    engine.connect(one, to: engine.mainMixerNode, format: AVAudioFormat(standardFormatWithSampleRate: rate, channels: 1))
    players[rate] = one
    return one
  }

  func play(_ pcm: [Float], rate: Double) {
    guard engine.isRunning, !pcm.isEmpty, let format = AVAudioFormat(standardFormatWithSampleRate: rate, channels: 1),
      let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(pcm.count)) else { return }
    buffer.frameLength = buffer.frameCapacity
    pcm.withUnsafeBufferPointer { buffer.floatChannelData![0].update(from: $0.baseAddress!, count: pcm.count) }
    still()
    count += 1
    let number = count
    if order.isEmpty { began = .now }
    order.append(number)
    waiting[number] = (Double(pcm.count) / rate, Double((pcm.reduce(0) { $0 + $1 * $1 } / Float(pcm.count)).squareRoot()) * 5)
    shows()
    let one = player(rate)
    one.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { [weak self] _ in Task { @MainActor in self?.played(number) } }
    if !held { one.play() }
  }

  private func played(_ number: Int) {
    guard waiting.removeValue(forKey: number) != nil else { return }  // one that was cut
    order.removeAll { $0 == number }
    began = .now
    shows()
  }

  private func shows() {
    plays = !order.isEmpty
    level = held ? 0 : order.first.flatMap { waiting[$0]?.loud }.map { min(1, $0) } ?? 0
  }

  /// The voice waits while he speaks, and goes on from there.
  func hold(_ on: Bool) {
    guard held != on else { return }
    still()
    held = on
    if on {
      if let first = order.first, let one = waiting[first] { waiting[first] = (max(0, one.seconds - Date.now.timeIntervalSince(began)), one.loud) }
      players.values.forEach { $0.pause() }
    } else {
      began = .now
      if engine.isRunning, !order.isEmpty { players.values.forEach { $0.play() } }
    }
    shows()
  }

  func cut() {
    waiting = [:]
    order = []
    players.values.forEach { $0.stop() }
    still()
    shows()
  }

  // The sound of work, a hand that types.

  func types(_ file: URL, from start: Double, to end: Double, loud: Float) {
    guard engine.isRunning, !plays, !held else { return }
    if typing?.url != file { typing = try? AVAudioFile(forReading: file) }
    guard let typing else { return }
    let rate = typing.processingFormat.sampleRate
    if soft == nil {
      let one = AVAudioPlayerNode()
      engine.attach(one)
      engine.connect(one, to: engine.mainMixerNode, format: typing.processingFormat)
      soft = one
    }
    soft?.stop()
    soft?.volume = loud
    soft?.scheduleSegment(typing, startingFrame: AVAudioFramePosition(start * rate), frameCount: AVAudioFrameCount((end - start) * rate), at: nil)
    soft?.play()
  }

  func still() { soft?.stop() }

  // The microphone.

  private func listens() throws {
    let input = engine.inputNode
    // What he hears in his ears does not come back into the microphone.
    let ears: Set<AVAudioSession.Port> = [.headphones, .bluetoothA2DP, .bluetoothHFP, .bluetoothLE]
    let open = !AVAudioSession.sharedInstance().currentRoute.outputs.contains { ears.contains($0.portType) }
    try input.setVoiceProcessingEnabled(open)
    if open { input.voiceProcessingOtherAudioDuckingConfiguration = .init(enableAdvancedDucking: false, duckingLevel: .min) }
    let from = input.outputFormat(forBus: 0)
    guard from.sampleRate > 0, let mic = Mic(from: from) else { throw Trouble.silent }
    let (frames, feed) = AsyncStream.makeStream(of: [Int16].self)
    // It runs on the thread of the sound. Without @Sendable it belongs to the main one, and the app ends at its first buffer.
    input.installTap(onBus: 0, bufferSize: 4096, format: from) { @Sendable buffer, _ in mic.takes(buffer).forEach { feed.yield($0) } }
    takes(frames)
  }

  private func reads(_ path: String) throws {
    let file = try AVAudioFile(forReading: URL(filePath: path), commonFormat: .pcmFormatInt16, interleaved: true)
    guard let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: AVAudioFrameCount(file.length)) else { throw Trouble.silent }
    try file.read(into: buffer)
    let pcm = Array(UnsafeBufferPointer(start: buffer.int16ChannelData![0], count: Int(buffer.frameLength)))
    let (frames, feed) = AsyncStream.makeStream(of: [Int16].self)
    takes(frames)
    watches.append(Task {
      var at = 0
      while !Task.isCancelled {
        feed.yield(at + Sound.frame <= pcm.count ? Array(pcm[at..<at + Sound.frame]) : Array(repeating: 0, count: Sound.frame))
        at += Sound.frame
        try? await Task.sleep(for: .milliseconds(100))
      }
    })
  }

  private func takes(_ frames: AsyncStream<[Int16]>) {
    reader?.cancel()
    reader = Task { [weak self] in
      for await pcm in frames { self?.hears(pcm, Double(pcm.reduce(0) { max($0, abs(Int($1))) }) / 32768) }
    }
  }

  private func watch() {
    let center = NotificationCenter.default
    watches.append(Task { [weak self] in
      for await note in center.notifications(named: AVAudioSession.interruptionNotification)
      where note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.began.rawValue { self?.taken() }
    })
    // Other headphones or a car: the formats are others from here on, so the whole engine begins anew.
    watches.append(Task { [weak self, engine] in
      // The echo canceller changes the format too as it begins, and the engine goes on then: to begin anew there would never end.
      for await _ in center.notifications(named: .AVAudioEngineConfigurationChange, object: engine) where !engine.isRunning {
        guard let self else { return }
        watches.forEach { $0.cancel() }
        watches = []
        cut()
        engine.inputNode.removeTap(onBus: 0)
        do { try await start() } catch { taken() }
        return
      }
    })
  }
}

/// Frames of a tenth of a second at 16 kHz from what the microphone gives. The thread of the sound alone calls it.
nonisolated final class Mic: @unchecked Sendable {
  private let converter: AVAudioConverter, to: AVAudioFormat
  private var rest: [Int16] = []

  init?(from: AVAudioFormat) {
    guard let to = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: Sound.hears, channels: 1, interleaved: true),
      let converter = AVAudioConverter(from: from, to: to) else { return nil }
    (self.to, self.converter) = (to, converter)
    converter.channelMap = [0]  // with voice processing on, a Mac or an iPad gives the raw microphones beside the clean one
  }

  func takes(_ buffer: AVAudioPCMBuffer) -> [[Int16]] {
    let room = AVAudioFrameCount(Double(buffer.frameLength) * to.sampleRate / buffer.format.sampleRate) + 32
    guard let out = AVAudioPCMBuffer(pcmFormat: to, frameCapacity: room) else { return [] }
    var given = false, why: NSError?
    converter.convert(to: out, error: &why) { _, status in
      status.pointee = given ? .noDataNow : .haveData
      defer { given = true }
      return given ? nil : buffer
    }
    rest += UnsafeBufferPointer(start: out.int16ChannelData![0], count: Int(out.frameLength))
    var frames: [[Int16]] = []
    while rest.count >= Sound.frame {
      frames.append(Array(rest.prefix(Sound.frame)))
      rest.removeFirst(Sound.frame)
    }
    return frames
  }
}
