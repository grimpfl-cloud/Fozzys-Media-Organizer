# Component review · Windows x64 beta

The MIT license covers original project code and documentation. Dependencies retain their own terms. Versions and hashes are pinned in requirements.txt and build.py. The source project excludes runtime binaries. This is a technical inventory and release checklist, not a legal clearance.

| Component | Observed license / evidence in the assembled package |
|---|---|
| CPython 3.12.10 embedded | Python Software Foundation license and incorporated notices in App/win/LICENSE.txt. Includes Windows runtime, SQLite, libffi and OpenSSL components. |
| WebView2Loader 1.0.2903.40 | Microsoft redistribution terms, App/WebView2-LICENSE.txt and WebView2-NOTICE.txt. Edge WebView2 Runtime is installed separately. |
| Pillow 13.0.0 | MIT-CMU, pillow distribution licenses directory |
| NumPy 2.5.5 | BSD and additional component licenses, including OpenBLAS, under numpy dist-info/licenses |
| rawpy 0.28.0 | MIT wrapper, LibRaw LGPL 2.1 text in rawpy dist-info/licenses |
| pymediainfo 8.0.0 | MIT wrapper, MediaInfoLib BSD-style notice in App/win/pymediainfo/License.html |
| pillow-heif 1.9.0 | BSD-3-Clause wrapper. Binary wheel declared GPLv2 in its bundled license notice. libheif 1.23.7 and libde265 1.1.3 are listed as LGPLv3. x265 4.3 is listed as GPLv2. See LICENSES_bundled.txt in the distribution and the listed MinGW runtime exceptions. |
| imageio-ffmpeg 0.8.2 | Wrapper notice in App/FFmpeg/imageio-LICENSE.txt. Separate FFmpeg 9.0.2 executable, GPLv3 build, see GPL-3.txt and Hinweise.txt. |
| Zig 0.13.0 | Build tool only. Review linked MinGW and compiler runtime notices when distributing the compiled launcher. |

## Before distributing the Windows package

The runtime is for internal testing. Do not publish the binary ZIP or build artifacts until the exact corresponding sources and build scripts for the shipped copyleft components, linked libraries, runtime redistribution terms and notices have been reconciled. Resolve the HEIF wheel's combined license declarations or replace it with a suitable build. Verify the actual FFmpeg configuration with ffmpeg.exe -buildconf and ffmpeg.exe -L. A link to an upstream release alone does not establish a match. Review codecs and patents in distribution jurisdictions. Retain all bundled notices.

References: [FFmpeg legal information](https://ffmpeg.org/legal.html), [GPLv3 section 6](https://www.gnu.org/licenses/gpl-3.0.html#section6), [pillow-heif](https://github.com/bigcat88/pillow_heif), [Gyan builds](https://www.gyan.dev/ffmpeg/builds/), [CPython distribution](https://www.python.org/ftp/python/3.12.10/), [WebView2 SDK](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.2903.40).

## 3.2 beta online packages

The Windows starter downloads CPython and WebView2Loader from their vendors. Both starters download six pinned wheels directly from files.pythonhosted.org. See App/wheels.json for exact per-platform URLs, sizes and hashes. The Flatpak uses the GNOME 50 runtime. Dependencies are stored locally after setup. Recheck all component obligations before redistributing any offline package.
