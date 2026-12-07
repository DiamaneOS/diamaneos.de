---
title: "Protected VMs for untrusted images and removable storage"
description: "How DiamaneOS parses untrusted images and removable storage in protected virtual machines."
lede: "Untrusted images and removable storage filesystems are parsed in protected VMs, not in the Android system."
---

{{< page-index >}}

Summary:

- Images in notifications, app icons, wallpapers and SD cards or USB drives contain untrusted bytes that the phone needs to parse before they are displayed to a user.
- On stock Android, this parsing is done directly by privileged system apps and the kernel so any bug in these parsers can affect the entire OS.
- DiamaneOS moves this parsing (image decoding for system processes and parsing of partition/filesystem of removable storage) into protected VMs. These VMs then return only raw pixels or file bytes.

## Reason to parse in VMs

Image parsers and filesystem drivers are written in memory-unsafe languages and bugs in them have resulted in real zero-click attacks:

- `libwebp` (WebP decoder) had a heap buffer overflow (CVE-2023-4863) which was exploited [[1]](https://nvd.nist.gov/vuln/detail/CVE-2023-4863) as part of the BLASTPASS zero-click attack on iPhones [[2]](https://blog.isosceles.com/the-webp-0day/) [[3]](https://citizenlab.ca/2023/09/blastpass-nso-group-iphone-zero-click-zero-day-exploit-captured-in-the-wild/).
- Google Project Zero showed another zero-click exploit on Samsung devices through a custom image codec in Skia [[4]](https://projectzero.google/2020/07/mms-exploit-part-1-introduction-to-qmage.html).
- Linux's exFAT driver had a stack overflow reachable from a crafted SD card (CVE-2023-4273) [[5]](https://nvd.nist.gov/vuln/detail/CVE-2023-4273).

The main issue is where these parsers run. SystemUI parses notification images from all apps. App icons are decoded by Launcher and Settings apps. `system_server` handles wallpapers. MediaProvider is responsible for thumbnails and photo-picker previews. Partition tables and filesystems of removable storage are handled by the Linux kernel. So, an exploit in any of these could reach the entire system.

Some phones come with Memory Tagging Extension (MTE) which provides hardware tagging to help catch most heap overflows and use-after-free bugs on the spot [[6]](https://source.android.com/docs/security/test/memory-safety/arm-mte). DiamaneOS supports phones without MTE. The hardened memory allocator from GrapheneOS does provide some protection against a few of these bugs but a parser bug in a privileged process can turn into an actual exploit. And even with MTE, not every bug can be caught. When these parsers are put inside protected VMs, a bug in them can only reach one file or one drive and provides protection from these bugs on phones without MTE.

## How these VMs work

Phones run a hypervisor under Android which splits memory between virtual machines. In Android's Virtualization Framework, a protected VM has its RAM completely unmapped from Android so even a compromised kernel from Android cannot access it [[7]](https://source.android.com/docs/core/virtualization).

Following kernel and guest changes are made to make these VMs reliable:

- **Reserved memory pool:** Protected VMs need all their memory up front. RAM after using Android gets fragmented so starting the VM can fail. DiamaneOS reserves a memory pool at boot (`reserve_mem`, mentioned in [device facts](#device-facts)) and lends 2 MiB memory blocks using `/dev/gunyah_vm_pool`. Blocks are zeroed when they come back. In case the pool gets full, approved VM managers fall back to the largest contiguous blocks of normal memory available.
- **Enforced hypervisor limits:** The last 4 KiB physical page below 4 GiB of memory (`0x0fffff000` to `0x100000000`) is marked `no-map` by Android's kernel so it is never lent out to the VM. All running VMs are also capped at combined 10,000 memory pieces and 1,800 stage-2 page tables. The 2 MiB blocks from the pool do not need extra page tables.
- **Minimal battery drain on idle:** To ensure that VMs don't keep the phone awake, three kernel changes are made: idle vCPU stall timer of the guest is deferred, empty scheduling reservations on idle guest vCPUs are stopped and `vm.compaction_proactiveness` is set to 0 so that `kcompactd` remains asleep until it's needed. With these, idle VMs wake up the phone at most about once every minute.
- **Small guest:** Instead of using Android's full Microdroid userspace, the VMs here boot one trimmed-down Linux kernel with a static `/init`.

{{< diagram "vm-overview" >}}

## Untrusted images

- **System-wide gate:** Each untrusted image that would be parsed through APIs in SystemUI, `system_server` and system apps goes through the decoder VM (other than exceptions mentioned in [limitations](#limitations)). Wallpapers get re-encoded from the pixels returned by the VM and notification and widget layouts get their images replaced by decoded bitmaps.
- **Two lanes:** A small lane handles icons and small images and a big lane handles large photos so that a huge photo cannot stall notifications or icons. A new worker spawns for each file and it is locked down to four system calls (`read`, `write`, `exit` and `sigreturn`). The buffers are wiped when the worker exits.
- **Clean icon copies:** App icons, splash screens and widget images are stored privately by `system_server` after they are parsed by the VM. Warm copies built on install or update keep showing on app updates until the new copy finishes building.
- **User separation:** Switching users/profiles restarts the VM so private images between two users are never shared.

{{< diagram "vm-decoder" >}}

## SD cards and USB drives

- **No kernel partition scanning:** Android's kernel does not scan partition tables on external disks (`CONFIG_BLK_NO_EXTERNAL_PART_SCAN`) and refuses `BLKPG` partition ioctls.
- **Locked-phone card hold:** While the phone is locked, any newly inserted SD card remains unpowered with zero MMC commands sent until unlock (an already mounted card keeps working).
- **Probe VM, per-drive VMs and `fsvmd`:** A read-only probe VM inspects the partition table and `vold` binds each public partition via device-mapper to that disk's sequence number (`diskseq`) so a swapped card fails old I/O right away. Each drive is assigned its own VM which serves FAT or exFAT files through `fsvmd`, a Rust FUSE server running as a dedicated user per drive. If VM memory runs short, drives reclaim OBB VMs first or wait with a notice but do not fall back to Android's kernel.
- **Repairs and formatting:** Disk checks, repairs and formatting run inside VMs. Android offers to format a drive only after two separate probe VMs agree that it has no readable filesystem. New SD cards can only work as portable storage. Cards adopted on the same phone with an earlier DiamaneOS release keep working with their keys on the phone, until a factory reset.

{{< diagram "vm-card-path" >}}

## Isolation and hardening

Normal apps cannot reach the decode service (`signature|privileged` with a caller allowlist), the clean icon store (blocked by SELinux) or `fsvmd`. MediaProvider still enforces Android's normal per-app storage permissions on top of the filesystem VM.

| | Stock Android | DiamaneOS |
| --- | --- | --- |
| Who parses a notification's image | SystemUI (holds every app's notifications) | a disposable VM worker holding only that file |
| What a decoder exploit reaches | memory of a privileged system process | one pipe, 4 syscalls, one file |
| Who parses an app's icon | Launcher, Settings and other system apps | the VM once, served to system apps as clean copies |
| Who parses a card's partitions and filesystem | the Linux kernel | a probe VM and a per-drive VM |
| SD card inserted while locked | kernel probes and mounts immediately | slot stays unpowered and held until unlock |
| Per-user content of two Android users | separate processes | never in the same VM run |

Every boundary process on the Android side runs in its own SELinux domain under strict seccomp filters that kill the process on any unexpected system call. Upstream Android launches `crosvm` with `--disable-sandbox` [[8]](https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/tags/android-17.0.0_r2/android/virtmgr/src/crosvm/args.rs#122), so DiamaneOS adds per-thread seccomp filtering to `crosvm` as well as filters on `virtmgr`, `early_virtmgr`, `fsvmd` and `fsvmd_launcher`. The Android-side reply parsers in the decode service, `fsvmd` and `vold` were also fuzzed against malformed VM replies.

{{< diagram "vm-layers" >}}

## Limitations

Device memory costs and VM limits are in the [device facts](#device-facts).

**Noticeable changes:**

- First-time images, widget previews, newly installed app icons and the first image after switching users or profiles can take a moment to appear.
- If an SD card was removed without ejecting first, when it is inserted back, it mounts as read-only briefly while its filesystem is checked.
- System image parsing is capped at 256 MiB per file (and 100 Mi pixels, so around 105 MP for full-resolution JPEGs).

**Not included in the VMs:**

- Regular apps still parse their own images inside their own sandbox.
- Isolated processes of system apps (such as Vanadium's photo picker decoder) parse outside the VM inside Android's strictest app sandbox, with no permissions, no app data and no access to other apps' content.
- The image gate covers Android's Java image APIs, not native code in a system process that bypasses them.
- Video, audio and web content stay in Android's existing media and browser sandboxes.
- The SD card protocol and USB mass storage, UAS and SCSI drivers stay with Android's kernel, limited by the locked-phone card hold and the USB-C port setting.

## Device facts

{{< protected-vm-facts >}}

## Sources

1. [NIST National Vulnerability Database, CVE-2023-4863: libwebp heap buffer overflow, exploited in the wild](https://nvd.nist.gov/vuln/detail/CVE-2023-4863)
2. [Isosceles, "The WebP 0day" (2023)](https://blog.isosceles.com/the-webp-0day/)
3. [Citizen Lab, "BLASTPASS: NSO Group iPhone Zero-Click, Zero-Day Exploit Captured in the Wild" (2023)](https://citizenlab.ca/2023/09/blastpass-nso-group-iphone-zero-click-zero-day-exploit-captured-in-the-wild/)
4. [Google Project Zero, "MMS Exploit Part 1: Introduction to the Samsung Qmage Codec and Remote Attack Surface" (2020)](https://projectzero.google/2020/07/mms-exploit-part-1-introduction-to-qmage.html)
5. [NIST National Vulnerability Database, CVE-2023-4273: exFAT stack overflow in the Linux kernel](https://nvd.nist.gov/vuln/detail/CVE-2023-4273)
6. [Android Open Source Project, "Arm Memory Tagging Extension"](https://source.android.com/docs/security/test/memory-safety/arm-mte)
7. [Android Open Source Project, "Android Virtualization Framework (AVF) overview"](https://source.android.com/docs/core/virtualization)
8. [Android Open Source Project, the Virtualization module's `android/virtmgr/src/crosvm/args.rs` at android-17.0.0_r2, which passes `--disable-sandbox`](https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/tags/android-17.0.0_r2/android/virtmgr/src/crosvm/args.rs#122)
