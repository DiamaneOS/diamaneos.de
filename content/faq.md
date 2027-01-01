---
title: "Frequently asked questions"
description: "Answers to common questions about DiamaneOS, installation, updates and privacy."
lede: "Installation, updates and privacy questions."
---

{{< page-index >}}

## Which phones are supported? {#device-support}

The [supported devices](/devices/) page lists the phones DiamaneOS runs on. Check it before installing. Similar model names do not imply compatible firmware or partitions.

## Why am I seeing a message about my bootloader not being locked during setup? {#bootloader-locking-setup}

The bootloader is still unlocked. Lock it before you continue: only a locked bootloader enforces verified boot, which stops a modified operating system from starting.

In the setup wizard, choose **Reboot to bootloader**, connect the phone to your computer and follow the [locking steps of the command-line guide](/install/cli/#locking-the-bootloader). They first check whether locking is safe. The [web installer](/install/web/#locking-the-bootloader) locks only straight after its own install, so install again with it and lock right away.

Locking erases the phone, as unlocking does, and setup starts again.

## What does the phone connect to by default? {#default-connections}

Each goes to a DiamaneOS server and can be changed or switched off. Some exist only on devices whose hardware uses them, and Settings shows a choice only where it applies:

- Internet connectivity checks and Certificate Transparency downloads: Settings > Network & internet.
- Attestation key provisioning and Widevine provisioning, on devices whose secure hardware uses them: Settings > Network & internet. Where attestation key provisioning is off by default, nothing is sent until you turn it on. Widevine connects when an app plays protected video. With Protected video (Widevine L1) turned on, it also connects after a start until the phone has its certificate.
- Satellite data (PSDS): Settings > Location.
- Location assistance (SUPL), passed on to Google through a DiamaneOS relay: Settings > Location.
- Network time: Settings > System > Date & time > Set time automatically.
- Network location is off by default: Settings > Location > Location services.

System and app updates check DiamaneOS's download servers.

## How do I use RCS? {#rcs}

RCS chats work in Google Messages with sandboxed Google Play, in the Owner user.

1. Install Google Play services from the App Store and Google Messages from the Play Store.
2. Make Google Messages the default SMS app.
3. Allow **Phone** for Google Play services under Settings > Apps > Google Play services > Permissions.
4. In Google Messages, turn on RCS under Settings > RCS chats.

Some networks check the SIM before RCS starts and stay on "Connecting" without it. For these, turn on **Allow ICC authentication with device identifiers** under Settings > Apps > Sandboxed Google Play > Play services special permissions. A notification points there when it is needed. Some carriers also need Google's Carrier Services app from the Play Store.

If RCS stayed on "Connecting" before these steps, clear Google Messages' storage and restart the phone, so it tries again.

If RCS shows "Connected" but chats still go out as SMS/MMS and RCS messages do not arrive, restart the phone.

## Why does a streaming app play only in low quality? {#streaming-quality}

Many streaming services offer HD only to phones with hardware-protected video (Widevine L1), which is off by default. On phones that support it, turn it on under Settings > Security & privacy > Exploit protection > Hardware video decoding > Protected video. Each service decides on the quality, and some do not offer HD to every phone.

It is off by default on purpose: it uses the chip maker's closed video code, and with it Widevine writes to the phone's secure storage at every start and whenever apps use it, as it also does on the stock OS. If the phone loses power during such a write, losing hardware attestation for good can't be ruled out on either system. Settings explains this before you turn it on.

Netflix keeps the level of its first start. If you used it before turning on Protected video, clear its storage once under Settings > Apps > Netflix > Storage & cache and sign in again. Downloads are lost.

## Why can't Auditor check my phone, or why does an app fail Play Integrity? {#attestation-off}

Both need certificates from Google, which are off by default on some phones. Turn them on under Settings > Network & internet > Attestation key provisioning. Auditor can then check the phone, and apps that ask only for Play Integrity's basic level work with sandboxed Google Play. The device and strong levels are for systems certified by Google, so apps that insist on them still refuse DiamaneOS.

They are off on purpose there: turning them on writes to the phone's secure storage once. If the phone loses power at that moment, it could lose hardware attestation for good, even with the stock OS. Settings explains this before anything is stored. More under [attestation](/documentation/attestation/#google-certificates).

## Which storage choice should I pick for Fairphone Camera? {#fairphone-camera-storage}

Pick [Storage Scopes](https://grapheneos.org/features#storage-scopes) when the app asks for photo access at its first start. Photos, videos and time-lapse then all work, and the app sees only the files it made itself.

With "Allow all", the app can read every photo and video on the phone, and time-lapse recordings are still not saved. For a time-lapse the app first creates a working file that is not a photo or video. Android keeps the shared photo folders for photos and videos only. That way an app with photo access cannot hide other files among your pictures: whatever it stores there shows up in the gallery, where you can see and delete it. Fairphone Camera was built for full file access and needs that working file and Storage Scopes allows creating this working file without giving it full file access.

You can switch later: Settings > Apps > Fairphone Camera > Permissions > Photos and videos > Storage Scopes.

## Is a microSD card encrypted? {#microsd}

No. A microSD card formatted as portable storage (FAT32 or exFAT) works like a USB drive: a computer, a camera or another phone can read it, so anyone who has the card can read its files. This is the same on every Android phone, and USB drives always work this way.

A card that a computer or camera already formatted works straight away as portable storage. DiamaneOS reads its partitions and filesystems inside a sealed virtual machine, and a card inserted while the phone is locked stays unpowered until unlock ([protected VMs](/documentation/protected-vms/#sd-cards-and-usb-drives)).

DiamaneOS no longer sets up new encrypted internal (adoptable) microSD storage, so a newly formatted card is always portable storage. A card that this phone formatted as encrypted internal storage with an earlier DiamaneOS release keeps working with its key stored on the phone and is never offered for formatting on scan. A card adopted on another phone, on the stock OS or before a factory reset cannot be read, because its key is gone. Choosing **Forget** for such a card, or losing the phone, makes its files unreadable for good. Keep a copy of important files elsewhere.

## Does a factory reset erase eSIMs? {#esim-reset}

Only when you choose it. In Settings > System > Reset options > Erase all data (factory reset), tick **Erase eSIMs**.

The choice works whether eSIM support is on or off. Settings > System > Reset options > Erase eSIMs erases them without a factory reset.

The box appears once an eSIM has been added since DiamaneOS was last installed. Otherwise turn on developer options by tapping **Build number** seven times under Settings > About phone. The box then appears, and it erases every eSIM on the phone.

A duress PIN or password always erases every eSIM, also while eSIM support is off.

## Why does adding a fingerprint fail at the last step? {#fingerprint-storage}

The phone keeps fingerprints in a small storage area that installing an OS does not erase. Fingerprints from an earlier OS can fill it. Adding one then stops at the last step, and a new one can be gone after the next restart.

DiamaneOS removes what other custom systems left there. Fingerprints from the stock OS are removed only when there is too little space for a new one, at the next restart. So restart the phone and try again.

If it still fails, take a bug report right after the failed try (Settings > System > Developer options > Bug report) and [report the problem](#reporting-problems). Name the OS that was on the phone before. The bug report holds personal data, so do not attach it to a public issue. A factory reset can make room, but it erases everything on the phone.

Do not erase or flash the `persist` partition, even if a guide elsewhere suggests it. It also holds calibration data of this one phone that cannot be restored from a download.

## Why do Bluetooth and Wi-Fi stay on in airplane mode? {#airplane-mode}

Airplane mode turns off the mobile network, Bluetooth and Wi-Fi. If you turn Bluetooth or Wi-Fi back on while airplane mode is on, the phone remembers that and leaves it on the next time you turn on airplane mode.

Bluetooth also stays on while headphones or another media device are connected.

To have airplane mode turn them off again, turn on airplane mode and then turn off Bluetooth or Wi-Fi. The phone remembers that too.

## Does the microphone work in emergency calls with the Moments switch down? {#moments-emergency-calls}

Not with the switch action **Camera and microphone off**. The kernel keeps the built-in microphones off while the switch is down, and it cannot tell an emergency call from any other call.

The phone then vibrates and shows **Slide the switch up** over the call. Sliding the switch up turns the microphones back on. The same message appears in any call within five minutes after an emergency call, in case the emergency service calls back.

## Why did my phone restart by itself? {#auto-reboot}

Auto reboot restarts the phone when it has not been unlocked for 12 hours. The restart puts your data back at rest, encrypted with keys that only your PIN, pattern, password or passphrase unlocks. Until the next unlock, the data is far harder to get at, even with an exploit.

Alarms still ring after a restart, but apps and messages wait for the unlock. To change the time or turn auto reboot off, go to Settings > Security & privacy > Exploit protection > Auto reboot.

## Why does Bluetooth turn off by itself? {#bluetooth-auto-off}

Bluetooth turns off after 10 minutes without a connected device. Bluetooth that is off cannot be reached, and the chip's firmware gets fixes only from the device maker.

To change this, choose another time or **Never** under Settings > Security & privacy > Exploit protection > Turn off Bluetooth automatically.

## Why does a video stay black or not play? {#unsupported-video}

By default, Android's sandboxed software decoders play all video, and they cannot handle every format. 10-bit HEVC, which many phones use for HDR videos, is missing.

To play such a video, open Settings > Security & privacy > Exploit protection > Hardware video decoding, choose Selected apps and restart the phone. Then allow the app that plays the video under Settings > Apps > *app* > Hardware video decoding. The hardware decoder is the chip maker's closed code, so allow it only for apps that need it.

## What does Communication scope do, and when should I use a profile instead? {#app-communication-scopes}

Under Settings > Apps > *app* > **Communication scope**, turning on **Restrict communication with other apps** hides that app and other user-installed apps in the same profile from seeing or communicating with each other. It blocks package visibility (including `QUERY_ALL_PACKAGES` and `<queries>`), activity starts, broadcasts, bound services, content providers, account queries, autofill and credential lookups, and package-naming system settings. System apps stay accessible. Turning it on or removing an allowed app closes the app so existing connections are dropped.

You can allow chosen peers in the **Allowed apps** list, including quick suggestions for your current launcher, browser, autofill service and keyboard. The rule is symmetric: if both apps are restricted, each must allow the other. Apps that share a user ID share one scope, and uninstalling a peer removes it from allowlists.

For sandboxed Google Play, restricting Google Play services hides other user-installed apps in the same profile from it unless you allow them. Google Play Store needs Google Play services to sign in and download apps, and Play Store will show **Install** for apps hidden from it. Picks from third-party file or document providers also require allowing that provider.

Communication scope is an extra hardening layer inside a profile, not a replacement for a separate user profile or Private Space. It does not isolate shared storage, network access, loopback sockets, the clipboard or colluding apps that talk through a server. Stopping installed-app enumeration also does not prevent general device fingerprinting, because apps can still use network, screen, locale, timing and other signals. For full isolation between apps, use separate user profiles or Private Space.

## Where should problems be reported? {#reporting-problems}

Send sensitive security reports to [security@diamaneos.de](mailto:security@diamaneos.de). Use the [issue tracker](https://github.com/DiamaneOS/issue-tracker/issues) for ordinary bugs, and [hello@diamaneos.de](mailto:hello@diamaneos.de) or the [contact form](/about/#contact) for general questions. Keep account tokens, private keys and identifying diagnostic data out of public reports.
