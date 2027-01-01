---
title: "Attestation for app developers"
description: "How an app can recognise a genuine, locked phone with DiamaneOS through Android's hardware attestation, alone or together with Play Integrity."
lede: "Recognise a genuine, locked phone with DiamaneOS."
---

In short:

- Google's Play Integrity gives DiamaneOS only its basic level. The device and strong levels are for systems certified by Google.
- Android's [hardware attestation](https://developer.android.com/privacy-and-security/security-key-attestation) shows whether a phone is genuine and locked and which key its system is signed with. It works without Google Play on the phone.
- An app that accepts DiamaneOS's key next to certified systems still keeps out unlocked phones and unknown systems.

## What to check {#checks}

The app creates a key with `setAttestationChallenge()` and sends its certificate chain to a server. The server checks the chain and these fields:

| Field | Accept |
|---|---|
| Certificate chain | Ends at one of Google's roots, with no [revoked](https://android.googleapis.com/attestation/status) certificate |
| Attestation record | Taken from the certificate nearest the root that has one. A chain with a second record is refused |
| `attestationChallenge` | The random value the server made for this request |
| `attestationSecurityLevel` and `keyMintSecurityLevel` | `TrustedEnvironment` or `StrongBox` |
| `deviceLocked` | `true` |
| `verifiedBootState` | `Verified`, or `SelfSigned` with DiamaneOS's key |
| `verifiedBootKey` | For `SelfSigned`: DiamaneOS's key ID |
| `osPatchLevel` | As recent as the app needs |
| `attestationApplicationId` | The app's package name and signing certificate |

DiamaneOS's key ID, also listed under [Public keys](/documentation/keys/#verified-boot-key):

```text
5c4c94ba54e9f4fe81dcfd77e9b919204f0a493593a2677b50498cbcb6cd8f8d
```

The same key is in a [signed list](#key-list) that a server can load.

- **Refuse a second record.** A key made on an unlocked phone can sign one more certificate with an invented record. A server that reads the record from the first certificate in the chain would believe it.
- **Compare the key.** `SelfSigned` alone only says that the phone started a system signed with some key other than the maker's.
- **Use the hardware list.** Take the lock state, boot state, boot key and patch level from `hardwareEnforced`. The app's name and signing certificate are in `softwareEnforced`. The system fills them in, so they count only once the boot state and key are right.
- **Trust all current roots.** Google publishes them as a [list](https://android.googleapis.com/attestation/root). DiamaneOS phones use the newer ECDSA root, so a server that knows only the RSA root refuses them.
- **Do not require StrongBox.** Phones without a secure element report `TrustedEnvironment`, and asking for a StrongBox key fails with `StrongBoxUnavailableException`.

Google's [verifier library](https://github.com/android/keyattestation) checks the chain, second records, revoked certificates and the security level. It checks the challenge and the app only when the server passes them in. With its default settings it also reports success for an unlocked phone or an unknown system. Its result names the lock state and the boot state but not the boot key, so the server has to check all three itself. By default it also accepts an app without a name on Android 15 and older, so use its strict setting for the app.

The [sample app and server](https://github.com/DiamaneOS/SampleAttestationApp) show these checks in small steps:

1. [Accept certified, locked phones](https://github.com/DiamaneOS/SampleAttestationApp/commit/ea3127e49923ddf430d71b76c5d0d7aebf1450b7)
2. [Accept DiamaneOS as well, by its verified boot key](https://github.com/DiamaneOS/SampleAttestationApp/commit/b4cabaa2a5e66e4ce69113229c7857ba7f05a764)

## Signed key list {#key-list}

A server can load DiamaneOS's keys instead of storing them in its code. Then a key change needs no new version of the server.

- [`attestation.json`](/keys/attestation.json) has two fields: `verifiedBootKeys`, the accepted keys as lowercase hex, and `timestamp`, the time it was signed in seconds since 1970. Attestation reports the key as bytes, so convert one of them before comparing.
- [`attestation.json.sig`](/keys/attestation.json.sig) is its signature, made with the [factory key](/documentation/keys/#factory-images).

```sh
curl -O https://diamaneos.de/keys/attestation.json -O https://diamaneos.de/keys/attestation.json.sig
echo 'diamaneos ecdsa-sha2-nistp521 AAAAE2VjZHNhLXNoYTItbmlzdHA1MjEAAAAIbmlzdHA1MjEAAACFBACmJiiZP4pfW69if2vZD+cF+mjSCsiL0o7WS97l6zzdqCr7WbyJxOIZq26UF1Fuhg2ZhkoelFwuTjMu7bDDk82l3QGz5MzhsivtpLaFALYYMV9V1r6pdsXziJCv8gAIb7oKoKEAqysvvEHnkyPGeTG3pR1W5CXDPvi2/W2drUQbzb9WLw==' > factory.p521
ssh-keygen -Y verify -f factory.p521 -I diamaneos -n "attestation keys" -s attestation.json.sig < attestation.json
```

It must print `Good "attestation keys" signature for diamaneos with ECDSA key SHA256:qlVJTyg91RNoWgol1XkF1rVCT9kbcZvxEa+TPYzlvFI`.

- **Keep the factory key in the server.** A key loaded together with the list proves nothing.
- **Check the signature every time,** before reading the list.
- **Check the namespace.** Accept only signatures made for `attestation keys`. The factory key signs other files too.
- **Refuse an older list.** If `timestamp` is lower than in the last accepted list, keep that one.
- **Keep the last accepted list** when a download or a check fails, and across restarts. Start a new server with a list that ships with it.
- **Use it only for `SelfSigned`.** Certified systems are recognised by `Verified`, not by this list.

## When a phone cannot attest {#unavailable}

On some phones the [certificates from Google](/documentation/attestation/#google-certificates) are off by default. Then creating a key with a challenge fails with a `ProviderException`. Its cause is a `KeyStoreException` with the code `ERROR_ATTESTATION_KEYS_UNAVAILABLE`. Keys without a challenge still work.

- **Do not only retry.** `isTransientFailure()` returns `true`, but the error stays until the setting is turned on. With the setting on, the same code means that the certificates have not arrived yet.
- **Name the setting.** It is under Settings > Network & internet > Attestation key provisioning.
- **Leave the choice to the user.** On some phones turning it on carries a small risk, which Settings explains first. Offer another way in, for example a second factor.
- **Make the second factor strong enough alone.** Any phone can claim that it cannot attest, so the claim proves nothing.

The sample [asks for a second factor](https://github.com/DiamaneOS/SampleAttestationApp/commit/103004b12256d9c65795adaea68deef66a78089c) in this case.

## Together with Play Integrity {#play-integrity}

Both orders work:

- **Play Integrity first.** Accept `MEETS_DEVICE_INTEGRITY` as before. If it is missing, ask for hardware attestation instead of refusing the phone.
- **Hardware attestation first.** Use Play Integrity only for phones that cannot attest.

`MEETS_BASIC_INTEGRITY` is no replacement for either. Google also gives it to unlocked phones, and only to apps that come from Google Play and [ask for it in the Play Console](https://developer.android.com/google/play/integrity/setup). On DiamaneOS it needs sandboxed Google Play and the certificates from Google.

## Limits {#limits}

Attestation shows which system started, not that the phone is free of harmful apps. [Attestation explained](/documentation/attestation/#limits-and-failures) describes the limits. For questions use the [contact form](/about/#contact).
