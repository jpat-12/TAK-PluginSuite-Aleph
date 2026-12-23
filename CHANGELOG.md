# Changelog

## 0.2.0 (early)

First tagged release. Draw an area on the map and get an offline package of open data for it: imagery, elevation,
roads, buildings and street-level photos. For infra-TAK servers, with plugins for ATAK 5.6, CloudTAK and WinTAK 5.6.

**New since 0.1.3**

- Choose the imagery source for each capture: USGS NAIP, USGS Imagery Only or Sentinel-2. Administrators can add more.
- Each layer says what it downloads and about how big it will be.
- Missing map tiles are tried again by themselves, and there is a **Retry missing tiles** button.
- Looking up a point also gives the nearest street address.
- CloudTAK: a slider compares a capture with the live map, each dataset can be switched on and off, and there is a
  legend. The plugin installs into the folder that current CloudTAK versions use.

**Security**

- Values written to the Caddy web server's settings are checked first.
- Repeated failed administrator sign-ins are slowed down.
- Downloaded packages can't be written outside the download folder.

**Not tested yet**

- `install.sh` on a real infra-TAK server.
- The CloudTAK plugin in a live CloudTAK.
- The ATAK plugin on a phone, including a capture used in airplane mode, and a full Gradle build of this version.
- The WinTAK plugin in a running WinTAK, or built against WinTAK since 0.1.3. WinTAK is end of life, so this part is
  released as it is and no more work is planned on it.
- USGS Imagery Only, Sentinel-2 and Mapillary photos against the live services.

What was tested: a live capture of a 1.88 km² area with an earlier version of the service (NAIP imagery, elevation,
roads and buildings), and the automated tests of the service, the ATAK code and the WinTAK code. The ATAK source
compiles against the 5.6.0 SDK.
[docs/VERIFY.md](docs/VERIFY.md) is the test list for a real server and phone.

## 0.1.x

Development versions, never released.
