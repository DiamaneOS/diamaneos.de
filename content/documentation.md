---
title: "Documentation"
description: "How to build DiamaneOS and how its services are run."
lede: "How DiamaneOS is built and served."
---

## Build and verification

[Build DiamaneOS](/build/) explains how to make user and development builds from source, check them against their build record and install them.

[Public keys](/documentation/keys/) lists the keys that factory images, phones and apps can be checked against.

[How releases are signed](/documentation/signing/) shows where the release keys live, what each one signs and what your phone checks before an update.

## Servers

[Servers and service boundaries](/documentation/servers/) describes the public services, hosting regions, isolation, monitoring and data handling. It links the configuration source of each service.

## Device security

[Attestation explained](/documentation/attestation/) describes independent verification, pairing and the limits of a successful result.

[Attestation for app developers](/documentation/app-developers/) shows how an app can recognise a genuine, locked phone with DiamaneOS.

[Screen lock explained](/documentation/screen-lock/) shows why your screen lock matters and how the generated passphrase works.

[Protected VMs for untrusted files](/documentation/protected-vms/) explains how images and removable storage that other people control are parsed in sealed virtual machines instead of the system itself.

The [known limitations](/limitations/) describe the hardware and firmware boundaries. [Security](/security/) explains how to report a vulnerability privately.
