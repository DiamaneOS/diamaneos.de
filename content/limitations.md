---
title: "Known limitations"
description: "What does not work, or is not verified, on DiamaneOS."
lede: "What does not work, or is not verified: first on every supported device, then on each device."
---

## All devices

- **No Play Integrity verdict.** Google's Play Integrity check gives DiamaneOS no verdict, not even basic integrity. Apps that require it, such as some banking and payment apps, refuse to work or limit features.
- **No new encrypted microSD (adoptable) storage.** A card adopted on the same phone with an earlier DiamaneOS release keeps mounting with its key on the phone, until a factory reset. New cards format as portable storage only and are read inside filesystem VMs ([protected VMs](/documentation/protected-vms/#sd-cards-and-usb-drives)).
- **No head trackers.** Head trackers on paired Bluetooth and USB devices do not work, because their parser is not shipped.
- **Behind GrapheneOS.** DiamaneOS follows one GrapheneOS release at a time. The [source manifest](https://github.com/DiamaneOS/platform_manifest) names it.
- **Emergency calls tested only in simulation.** No call to an emergency number has been made.
- **Wi-Fi calling needs a restart after a clean install.** On the first start, Wi-Fi calling and VoLTE can stay unavailable. The phone then offers a restart, which brings them up.

{{< device-limitations >}}
