import Foundation

/// Sound in 4 bits a sample (IMA ADPCM), as `sound.py` writes and reads it. Each packet starts with the state of the coder, so it reads alone.
nonisolated enum Sound {
  static let hears = 16000.0, frame = 1600

  private static let steps = [
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190,
    209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499,
    2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385,
    24623, 27086, 29794, 32767,
  ]
  private static let moves = [-1, -1, -1, -1, 2, 4, 6, 8]

  private struct State {
    var guess: Int, index: Int

    mutating func takes(_ code: Int) {
      let step = steps[index]
      let move = (step >> 3) + (code & 4 != 0 ? step : 0) + (code & 2 != 0 ? step >> 1 : 0) + (code & 1 != 0 ? step >> 2 : 0)
      guess = min(32767, max(-32768, guess + (code & 8 != 0 ? -move : move)))
      index = min(88, max(0, index + moves[code & 7]))
    }
  }

  /// The packet of an even count of samples. `index` is where the next one starts.
  static func pack(_ pcm: [Int16], index: inout Int) -> Data {
    var state = State(guess: Int(pcm[0]), index: index), out = Data(capacity: 4 + pcm.count / 2), half = 0
    out.append(contentsOf: [UInt8(truncatingIfNeeded: state.guess), UInt8(truncatingIfNeeded: state.guess >> 8), UInt8(index), 0])
    for (at, sample) in pcm.enumerated() {
      let step = steps[state.index]
      var gap = Int(sample) - state.guess, code = 0
      if gap < 0 { code = 8; gap = -gap }
      if gap >= step { code |= 4; gap -= step }
      if gap >= step >> 1 { code |= 2; gap -= step >> 1 }
      if gap >= step >> 2 { code |= 1 }
      state.takes(code)
      if at & 1 == 0 { half = code } else { out.append(UInt8(half | code << 4)) }
    }
    index = state.index
    return out
  }

  static func unpack(_ packet: Data) -> [Float] {
    let bytes = [UInt8](packet)
    guard bytes.count > 4 else { return [] }
    var state = State(guess: Int(Int16(bitPattern: UInt16(bytes[0]) | UInt16(bytes[1]) << 8)), index: min(88, Int(bytes[2])))
    var out: [Float] = []
    out.reserveCapacity((bytes.count - 4) * 2)
    for byte in bytes[4...] {
      for code in [Int(byte & 15), Int(byte >> 4)] {
        state.takes(code)
        out.append(Float(state.guess) / 32768)
      }
    }
    return out
  }
}
