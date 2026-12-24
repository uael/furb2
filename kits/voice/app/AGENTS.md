# The iPhone app of the kit voice

`Line` holds the connection and what waits, `Audio` the microphone and the voice with the echo canceller of the phone, `Call` the state and the sounds, `App` the views. It hears with the phone locked and keeps on the disk what the server does not have.

- `try.py app FOLDER` plays a talk on an iPhone of the simulator that it makes and takes away. It holds 11 GB, so the folder makes it wait for its place. It waits for the file in which the app keeps what he said and never for a second.
- Code of the app belongs to the main thread unless it says otherwise, and a closure that another thread calls ends the app. So each closure that a framework calls says `@Sendable`, as the tap of the microphone, which no simulator plays.
- The only account in Xcode can be that of an employer. The person signs in with his own under Settings, Apple Accounts, and `open -g -a Xcode app/Voice.xcodeproj` brings its free team into `defaults read com.apple.dt.Xcode IDEProvisioningTeamByIdentifier`.
- Onto a phone in developer mode, whose id `xcrun devicectl list devices` names: `xcodebuild -project app/Voice.xcodeproj -scheme Voice -destination 'platform=iOS,id=<phone>' -derivedDataPath <folder> -allowProvisioningUpdates DEVELOPMENT_TEAM=<team> PRODUCT_BUNDLE_IDENTIFIER=<a name of his own> build`, then `xcrun devicectl device install app --device <phone> <folder>/Build/Products/Debug-iphoneos/Voice.app`.
- Start it once with the address that `/voice` shows, which it keeps: `xcrun devicectl device process launch --device <phone> <that name> -- -address <address>`. The first start is refused until he trusts the account under General, VPN & Device Management: tell him so before, and start it in a loop. A free account signs for 7 days.
- Not proven on a phone: its echo, a phone call, a locked screen, AirPods and a car. The simulator has none of them.
