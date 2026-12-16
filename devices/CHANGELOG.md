# Changelog

All notable changes to the Behaverse Devices Schema are documented in this file.

## [26.1217] - 2026-12-17

### Breaking

- `platform` is renamed `os_name`: "Operating system of the device", beside `os_version`.
  "Platform" also names what a program runs on, the web included, which the trial
  family's run log records in `engine_platform`. `web` leaves the column's examples, since
  it is not an operating system. A file that writes `platform` is refused. A dataset
  migrates by renaming the column; a device row that says `web` leaves `os_name` empty,
  and `web` goes to `engine_platform` on each run-log row whose `device_id` names that
  device.

## [26.1213] - 2026-12-13

### Added

- `device_type` (optional): the kind of device, `phone`, `tablet`, `laptop` or `desktop`.
  The list is open: another value is accepted.
- `device_type_source` (optional): the provenance class of `device_type`, with the values
  of `CalibrationSourceEnum`, as `screen_size_source` has.
- Two values in `CalibrationSourceEnum`: `selfreport`, for a value the participant stated
  or one derived from it, and `did_not_know`, for a participant who was asked and answered
  that they did not know.
- **Custom columns.** `devices.csv` accepts a column a dataset adds, when its name matches
  `^custom_[a-z][a-z0-9_]*$` (e.g., `custom_headphones_present`). Any other column the
  schema does not define is still refused, and each custom column is described in the
  codebook of the dataset card.

## [26.0810] - 2026-08-10

### Added

- Initial release of the `devices` family: the `Device` table specifying `devices.csv` —
  one row per recording device at the dataset root, keyed by `device_id`. Groups: identity
  (`platform`, `os_version`), display (`screen_size_cm`, `screen_resolution`,
  `screen_refresh_rate`, `device_pixel_ratio`, `screen_count`), calibration (`px_per_cm`
  with method, timestamp, and `pixel_aspect_verified`), capability (`camera_present`,
  `microphone_present`, `touch_capable`, `input_devices`), and provenance
  (`screen_size_source`/`px_per_cm_source` — `auto` · `confirmed` · `calibrated` ·
  `declined` — plus `dpi_raw` for audit). Physical lengths are centimetres (÷100 maps to
  BIDS' metres). Runs link to devices via the trial family's `StudyflowLog.device_id`;
  run-lifetime facts (engine, viewing distance) deliberately stay on the run log.
