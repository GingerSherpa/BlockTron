# BlockTron
BlockTron Code Repo to power BlockTron LED dashboard

Designed for Adafruit CircuitPython 9.2.7 on 2025-04-01; Adafruit MatrixPortal S3 with ESP32S3

# VS Code Setup
- Install VS Code
- Install VS Code Extension "CircuitPython" by joedevivo

# General CircuitPython Setup
- Pull down Version 9.x Adafuit CircuitPython libraries from https://circuitpython.org/libraries
- Unpack the bundle zip file
- Create a "lib" folder under the project's "Source" folder
- From the bundle folder, copy all dependent libraries (folder) from the "lib" subfolder into the project's "lib" folder. Note: To find dependnecies, see "import" references at top of each script
- Install the IDE to interact with the device: https://codewith.mu/
- Create the following configuration files and their configurations under ./Source directory:
    - `"settings.toml"` and populate configurations below with the appropriate SSID and password:

  ```toml
  CIRCUITPY_WIFI_SSID = "<Your Local SSID>" 
  CIRCUITPY_WIFI_PASSWORD = "<Your SSID Password>"
  ```

    - `"device_keys.json"` with the specific device configurations (Template below) and their values (See product owner):

  ```json
  {
    "deviceId": "<deviceId>",
    "apiKey": "<apiKey>"
  }
  ```

# Connect The Device
- Plug in the device to your PC. 
- Start up Mu IDE. If prompted to select mode, select "CircuitPython".

# Dev Deployment in VS Code
- Go to command palette and type "Tasks: Run Tasks"
- Select or Type "Deploy to CircuitPython Device"

# Local Display Emulator (Dev Only)
Preview the 64x32 LED panel and prototype new screen concepts locally without
copying files to the physical device (`emulator/` is strictly dev tooling and
is never deployed to `CIRCUITPY`):

```bash
python3 emulator/server.py
```

This requires Python 3.10 or newer and no third-party packages. On Windows, use
`py emulator\server.py`. Then open
[http://127.0.0.1:8765](http://127.0.0.1:8765), or run the VS Code task
`Preview LED Display`.

### Features
- **BTC dashboard & ticker preview:** reads text layers from `Source/code.py`
  and all checked-in `Source/fonts/*.bdf` fonts without importing firmware or
  exposing Wi-Fi settings, API URLs, or device keys.
- **Standalone concept screen sandbox:** drop any Python script into
  `emulator/screens/` (see `emulator/screens/example_concept.py`) or pass
  `--screen path/to/concept.py` to prototype any 64x32 bitmap screen using the
  zero-dependency `displayio` shims in `emulator/shims.py`. Declare `PARAMS`
  and `PRESETS` to get live sidebar controls and hot reload on save.
- **Layout debugging & PNG export:** hover the panel for `(x, y)` coordinates
  and pixel colors, toggle center/margin `Guides`, adjust LED brightness
  (1–10), and click `Save PNG` to export clean screenshots for PRs.
- **Branch-switch safe:** the browser UI is loaded into memory at startup, and
  `--project-root` lets a stable emulator checkout watch another worktree:

```bash
python3 /path/to/emulator-checkout/emulator/server.py \
  --project-root /path/to/feature-checkout \
  --screen /path/to/my_concept.py
```

Run its dependency-free test suite with:

```bash
python3 -m unittest discover -s emulator/tests -v
```

The emulator covers display layout and concept prototyping only. Network, OTA,
memory, and hardware behavior still require a MatrixPortal device.

# Important Identifiers
- microconstroller.nvm has a few flags:
  - Index 0:
    - 0: Normal mode
    - 1: Active Download (set usb to readonly)
    - 2: Pending Verify
    - 3: Swap Pending (boot.py)
  - Index 1:
    - The value here is a ticker for retries in attempting to update before a rollback occurs.
