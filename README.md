# 3D Printer for Home Assistant

A 3D printer arrives in Home Assistant as dozens of loose sensors. **3D Printer** turns them into one `3d_printer.*` entity: a compact tile on your dashboard, and everything else in a dialog when you tap it. The picture of the print, the camera, progress, temperatures, and the spools in your AMS.

<p>
  <img src="docs/tiles.png" alt="Two tiles of a printer that is printing" width="560"><br>
  <img src="docs/dialog_dark.png" alt="Dialog with the model, progress and controls" width="270">
  <img src="docs/dialog_filament.png" alt="Dialog with temperatures and AMS spools" width="270">
  <img src="docs/dialog_light.png" alt="The same dialog in a light theme" width="270">
</p>

## Install

1. Add `https://github.com/thomastunc/ha-3d-printer` as a custom repository of type *Integration* in HACS or the Marketplace, and download **3D Printer**.
2. Restart Home Assistant.
3. Go to *Settings → Devices & services → Add integration → 3D Printer*.
4. Pick your printer's device. Its entities are matched for you; check them and finish.

You need Home Assistant 2026.1 or newer, and an integration that talks to the printer first, such as [ha-bambulab](https://github.com/greghesp/ha-bambulab). The new entity is attached to that printer's device, so it follows its area. You don't need a dashboard resource, because the integration loads its own frontend.

## Supported printers

| Integration | Status, progress, temperatures | Picture | Camera | Pause / resume / stop | Filament |
|---|---|---|---|---|---|
| **Bambu Lab** (ha-bambulab) | ✓ | ✓ | ✓ | ✓, if the printer allows it | AMS and external spool |
| **PrusaLink** | ✓ | ✓ | – | ✓ | – |
| **OctoPrint** | ✓ | – | choose | ✓ | – |
| **Moonraker** (Klipper) | ✓ | ✓ | choose | ✓ | – |

These have a profile, written against their source code. It has been tried on a Bambu Lab P2S; the others are tested with entities shaped like theirs, so reports are welcome. Any other integration works too: its entities are matched on keywords, and you can correct every one of them.

### Controlling a Bambu Lab printer

Recent Bambu Lab firmware refuses control by anything but Bambu's own software, so without extra steps you only get the information and the light. To pause, resume and stop from Home Assistant, switch the printer to **LAN Only Mode** and turn on **Developer Mode** on its screen ([Bambu's instructions](https://wiki.bambulab.com/en/knowledge-sharing/enable-developer-mode)). The price is that the printer leaves Bambu Cloud: Bambu Handy and printing over the internet stop working. Once ha-bambulab has the buttons, 3D Printer picks them up by itself.

## What you get

**States:** `offline` · `idle` · `preparing` · `printing` · `paused` · `attention` · `finished` · `cancelled` · `failed` · `error`

A Bambu Lab printer also reports `failed` when you cancel a print yourself.

**Attributes:** job name, stage, progress, current and total layer, start and finish time, remaining time, the temperatures and targets of nozzle, bed and chamber, door, active filament, filament units with their spools, alerts with their text, and the linked entities.

**Actions:** `3d_printer.pause`, `3d_printer.resume` and `3d_printer.stop`, for printers that allow it.

**Tile:** the normal tile card. While there is a print it is coloured and shows when it will be ready, with a thin line for the progress. It turns to your theme's warning colour when the printer needs you, and red after a failure.

```yaml
type: tile
entity: 3d_printer.bambu_p2s
show_entity_picture: true  # optional: the model instead of the icon
color: orange              # optional
```

**Dialog:** the picture of the model or a live look through the camera, the progress, temperatures, the AMS with its spools, humidity and drying, the light, and details. Tap a temperature or spool for its history. Stopping a print takes a second tap.

Open the dialog from any other card:

```yaml
tap_action:
  action: fire-dom-event
  printer_3d_dialog: 3d_printer.bambu_p2s
```

## Automations

```yaml
triggers:
  - trigger: state
    entity_id: 3d_printer.bambu_p2s
    from: printing
    to: finished
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ state_attr('3d_printer.bambu_p2s', 'job_name') }} is ready"
```

In templates use `states('3d_printer.bambu_p2s')`. The short form `states.3d_printer…` doesn't work, because the name starts with a digit.

## Notes

- A change of state shows at once; temperatures and progress are collected and written at most every 5 seconds, and temperatures and spools are kept out of the database. The original sensors keep their history.
- 3D Printer is set up as a helper, because it adds its own entity type. You can find it under both *Integrations* and *Helpers*.
- The theme variable `printer-3d-color` changes the default colour.
- `3d_printer` is not a core domain, so Assist, Google Assistant and Alexa don't know it. If Home Assistant ever adds one, remove this integration.

## Development

```bash
pip install -r requirements_test.txt
pytest
```

To add a brand, add a profile to `custom_components/3d_printer/discovery.py` and a test to `tests/test_brands.py`.

Not affiliated with Bambu Lab, Prusa, OctoPrint or Klipper.

## License

MIT
