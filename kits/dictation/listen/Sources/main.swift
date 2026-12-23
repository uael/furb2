// listen: the speech and the translation of this Mac, with no key and no network once its model stands. Whisper large-v3 turbo runs on the
// Neural Engine, so it takes no memory of the GPU, and macOS translates.
//
//   listen <folder of the models>
//
// It writes {"waits": why} while it makes itself ready, then {"ready": true}. Then each line of JSON that it reads gets one line back, in order:
//   {"sound": 16 kHz of one channel with 16 bits, in base64, "terms": [the words to expect]}   {"text": what is said}
//   {"text": a text, "to": the name of a language}                                             {"text": the same in that language}
// A fault of one line is {"fault": why}. It ends when its input does.
import Foundation
import NaturalLanguage
import Translation
import WhisperKit

let model = "openai_whisper-large-v3-v20240930_turbo_632MB"
/// Each term of the glossary costs time before the first word, and Whisper reads 224 tokens of it at most.
let mostTokens = 100

struct Ask: Decodable {
  var sound: Data?
  var terms: [String]?
  var text: String?
  var to: String?
}

struct Fault: LocalizedError {
  let errorDescription: String?
  init(_ why: String) { errorDescription = why }
}

func say(_ line: [String: Any]) {
  guard let data = try? JSONSerialization.data(withJSONObject: line) else { return }
  FileHandle.standardOutput.write(data + Data([10]))
}

/// The folder of the model, which comes from Hugging Face the first time.
func folder(in models: URL) async throws -> URL {
  let place = models.appending(path: "models/argmaxinc/whisperkit-coreml/\(model)")
  if ["AudioEncoder", "TextDecoder", "MelSpectrogram"].allSatisfy({ FileManager.default.fileExists(atPath: place.appending(path: "\($0).mlmodelc").path) }) {
    return place
  }
  return try await WhisperKit.download(variant: model, downloadBase: models) { progress in
    say(["waits": "gets the speech model of 632 MB: \(Int(progress.fractionCompleted * 100)) %"])
  }
}

/// Who asks has heard a voice already, so no doubt of the model about that throws the words away.
func heard(_ kit: WhisperKit, _ sound: Data, _ terms: [String]) async throws -> String {
  let samples = sound.withUnsafeBytes { $0.bindMemory(to: Int16.self).map { Float(Int16(littleEndian: $0)) / 32768 } }
  var options = DecodingOptions(task: .transcribe, detectLanguage: true, skipSpecialTokens: true, withoutTimestamps: true, firstTokenLogProbThreshold: nil, noSpeechThreshold: nil)
  if !terms.isEmpty, let words = kit.tokenizer {
    var tokens: [Int] = []
    for term in terms {
      let more = words.encode(text: " \(term),").filter { $0 < words.specialTokens.specialTokenBegin }
      guard tokens.count + more.count <= mostTokens else { break }
      tokens += more
    }
    options.promptTokens = tokens
  }
  let said = try await kit.transcribe(audioArray: samples, decodeOptions: options)
  return said.map(\.text).joined(separator: " ").trimmingCharacters(in: .whitespacesAndNewlines)
}

/// The text in a language that is named in English, as "French". A text that stands in it already comes back as it is.
func translated(_ text: String, to name: String) async throws -> String {
  let english = Locale(identifier: "en")
  guard let code = Locale.LanguageCode.isoLanguageCodes.first(where: { english.localizedString(forLanguageCode: $0.identifier)?.lowercased() == name.lowercased() }) else {
    throw Fault("macOS knows no language \(name)")
  }
  let recognizer = NLLanguageRecognizer()
  recognizer.processString(text)
  guard let from = recognizer.dominantLanguage?.rawValue, from != code.identifier else { return text }
  guard #available(macOS 26.0, *) else { throw Fault("macOS translates for a program from version 26 on, so the words stand as spoken") }
  let (source, target) = (Locale.Language(identifier: from), Locale.Language(languageCode: code))
  do {
    return try await TranslationSession(installedSource: source, target: target).translate(text).targetText
  } catch {
    let spoken = english.localizedString(forLanguageCode: from) ?? from
    throw Fault("macOS did not translate \(spoken) to \(name). It needs both in System Settings, General, Language & Region, Translation Languages: \(error.localizedDescription)")
  }
}

@main struct Listen {
  static func main() async {
    do {
      let models = URL(fileURLWithPath: CommandLine.arguments[1])
      let place = try await folder(in: models)
      say(["waits": "makes the speech model ready for this Mac, which takes some minutes the first time"])
      let kit = try await WhisperKit(WhisperKitConfig(modelFolder: place.path, tokenizerFolder: models, verbose: false, logLevel: .none, prewarm: true, load: true, download: false))
      say(["ready": true])
      let json = JSONDecoder()
      while let line = readLine() {
        do {
          let ask = try json.decode(Ask.self, from: Data(line.utf8))
          if let sound = ask.sound {
            say(["text": try await heard(kit, sound, ask.terms ?? [])])
          } else {
            say(["text": try await translated(ask.text ?? "", to: ask.to ?? "English")])
          }
        } catch {
          say(["fault": error.localizedDescription])
        }
      }
    } catch {
      say(["fault": error.localizedDescription])
      exit(1)
    }
  }
}
