# Aleph for TAK

**Draw an area on your TAK map and get back an offline map package of it:** aerial imagery, terrain height, roads,
trails, buildings, water, power lines and street-level photos. Load it before you go somewhere without a signal.

One server does the work, so nobody has to collect imagery and elevation from several websites by hand. All of it is
open data, so it may be used offline.

**New to TAK?** TAK (Team Awareness Kit) is a family of map apps that show a team where everyone is: **ATAK** on
Android, **WinTAK** on Windows and **CloudTAK** in a web browser. A **data package** is a zip file that those apps can
import. [infra-TAK](https://github.com/takwerx/infra-TAK) is a free toolkit that installs a TAK server and manages it
from a web page.

> **Status: early (0.2.0).** There is no ready-made download for the ATAK and WinTAK plugins, so you build them. The
> capture service has been run on a real area. The full installer hasn't been run on a real server yet, and the plugins
> haven't been tested on a phone, in a running WinTAK or in a live CloudTAK. Details:
> [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md#status). What changed: [CHANGELOG.md](CHANGELOG.md).

## What it looks like

![ATAK with the Aleph panel open: the area Search sector 3 chosen on the map, layers with their estimated sizes, a Capture area button, and a finished capture with a Download and import button](docs/images/atak-panel.png)

*ATAK: choose an area and layers, start the capture, then import the finished package. Simulated: the plugin's own
panel beside a drawn map, made-up captures.*

![CloudTAK with the Aleph Capture panel: the same area and layer choices, a running capture with its progress, and a finished one with Imagery, OSM, Compare and download buttons](docs/images/cloudtak-panel.png)

*CloudTAK: the same steps in a web browser. The real panel beside a drawn map, made-up captures.*

## How it works

```mermaid
flowchart LR
    A["You draw an area<br/>in ATAK, WinTAK or CloudTAK"] --> B["Aleph service<br/>on your infra-TAK server"]
    C["Open data<br/>USGS, AWS terrain,<br/>OpenStreetMap, Mapillary"] --> B
    B --> D["Data package (zip)"] --> E["Your TAK app,<br/>offline"]
```

## What you need

- A server that already runs **infra-TAK**, with a domain name, and administrator (`sudo`) access to it
- For ATAK or WinTAK users: a developer to build the plugin once
- For CloudTAK users: CloudTAK on the same server

## Install the server part

1. Sign in to the infra-TAK server over SSH and run:

   ```bash
   git clone https://github.com/jpat-12/TAK-PluginSuite-Aleph.git
   sudo bash TAK-PluginSuite-Aleph/infratak/install.sh --cloudtak
   ```

   Leave out `--cloudtak` if you don't run CloudTAK. With it, CloudTAK is rebuilt too.
2. Open your infra-TAK console. There is now an **Aleph for TAK** card and a link in the sidebar.
3. Open **Aleph → Open Aleph admin**.
4. Create a **client** token for each ATAK or WinTAK user. A token works like a password, so send it privately.

The website address is `https://aleph.<your domain>`. That name must point to your server in DNS.

**Update:** run `git pull` in the folder, then the same install command. **Remove:**

```bash
sudo bash /opt/aleph-tak/bin/uninstall.sh              # add --cloudtak if you installed that part
sudo bash /opt/aleph-tak/bin/uninstall.sh --purge      # also deletes the saved data
```

## Use it

1. Open Aleph in your TAK app: from the toolbar in ATAK, **Home → Tools** in WinTAK, or the menu in CloudTAK.
2. In ATAK and WinTAK, paste the server address and your token once. CloudTAK needs neither.
3. Choose the area: draw it, pick a shape that is already on the map, or use the map view.
4. Tick the layers you want and check the size estimate.
5. Start the capture. When it's ready, the plugin downloads the package and imports it.

Packages are kept on the server for 72 hours. Large areas take longer and make bigger files, so start small.

**Street-level photos** need a free [Mapillary](https://www.mapillary.com) token, which the administrator enters on the
Aleph admin page.

## If something goes wrong

| Problem | What to check |
|---|---|
| No Aleph card in the console | Run the install command again, then reload the page |
| The app can't connect | The address must start with `https://`, and `aleph.<your domain>` must point to the server |
| The token is refused | Create a new **client** token on the admin page and paste it again |
| Parts of the imagery are missing | The data source may have failed for a moment. Use **Retry missing tiles** |

## Build the plugins (developers)

The ATAK SDK is a free download from [tak.gov](https://tak.gov) with an account. WinTAK is end of life: for new
desktop set-ups consider TAKX, which Aleph doesn't have a plugin for yet.

| Client | Command | Output |
|---|---|---|
| ATAK (5.6 SDK) | `cp atak/local.properties.example atak/local.properties` (edit paths), then `cd atak && JAVA_HOME="C:/Program Files/Android/Android Studio/jbr" ./gradlew assembleCivDebug testCivDebugUnitTest` | `atak/app/build/outputs/apk/civ/debug/ATAK-Plugin-Aleph-<ver>-ATAK-5.6-civ-debug.apk` |
| WinTAK (5.6) | `dotnet build wintak/AlephWinTak -c Release` (needs WinTAK installed); install: elevated `.\wintak\install.ps1`; tests: `dotnet test wintak/AlephWinTak.Tests` | `wintak/AlephWinTak/bin/Release/AlephWinTak.dll` → `<WinTAK>\Plugins\` |
| CloudTAK (13.14 and 13.1xx layouts) | compiled inside CloudTAK by `cloudtak/install.sh`; check without deploying: `CLOUDTAK_DIR=/path/to/CloudTAK node cloudtak/check-in-cloudtak.mjs` | baked into the CloudTAK API image |
| Service | `cd service && python -m unittest discover -s tests -t .` | runs from source; `install.sh` sets up its venv |

## More documentation

| Document | For |
|---|---|
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | How the code is laid out, what is finished and why it works this way |
| [docs/API.md](docs/API.md) | The service's API and the package format |
| [docs/INFRATAK-COMPATIBILITY.md](docs/INFRATAK-COMPATIBILITY.md) | Which infra-TAK versions it works with, and how that is tested |
| [docs/VERIFY.md](docs/VERIFY.md) | The test to run before a release |

Built from [Belluxx/Aleph](https://github.com/Belluxx/Aleph) (MIT), with every Google source replaced by open data.

## Attribution

Capture code derived from Aleph © 2026 Belluxx (MIT, `service/aleph_tak/core/LICENSE-ALEPH`).
Every package carries `ATTRIBUTION.txt` for its sources: USDA NAIP via USGS (public domain), AWS
Terrain Tiles / Tilezen sources, © OpenStreetMap contributors (ODbL), Mapillary contributors
(CC BY-SA 4.0).
