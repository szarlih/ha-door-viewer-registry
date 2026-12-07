# Door Viewer Registry 0.1.3

Local Home Assistant event image archive. No live stream, external service, or extra Python package is required.

## Install

[![Open Marketplace repository on My Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=szarlih&repository=ha-door-viewer-registry&category=integration)

1. In HACS, open Custom repositories and add this repository as an Integration.
2. Download Door Viewer Registry and restart Home Assistant.
3. Open Settings > Devices & services > Add integration > Door Viewer Registry.
4. Select the event image entity and optionally the alarm type sensor. Set retention.
5. Reload the browser. The card JavaScript is registered automatically by the integration.
6. Add a manual dashboard card:

```yaml
type: custom:door-viewer-registry-card
```

The card follows the HA language (Polish or English). Switch between list and grid views using the card controls. Dates and times use the configured Home Assistant time zone, with browser time zone as fallback. Today and Yesterday labels update at local midnight. Archive size is displayed in MiB with locale-aware formatting. Retention uses whole days where possible. If the card is initially unavailable, restart Home Assistant and hard-refresh or reopen the dashboard. It refreshes on WebSocket event notifications, groups events by date, filters by alarm type and opens a larger image on click.

## Changes in 0.1.3

- Clearer archive statistics and localized retention and size labels.
- List/grid switch with date grouping, Today and Yesterday labels.
- Explicit Home Assistant time zone for event display.
- No database or retention-policy changes.

## Storage and retention

Images and metadata are stored together in `/config/.storage/door_viewer_registry/events.sqlite3`. Images are served through authenticated API endpoints with source entity read permission checks. Only the JavaScript card is in www. Cleanup runs daily at 03:00 local HA time and on startup; expired events are excluded from API responses immediately; physical rows may remain for up to another 24 hours while HA is running. The card schedules local expiry without polling. Sensor statistics refresh on archive updates and daily cleanup. SQLite may retain allocated empty disk pages for reuse; the storage sensor reports live image payload bytes, not database file size. Secure deletion is enabled for SQLite rows, but old backups and filesystem-level copies are outside the retention policy. The initial available source image is imported if within retention. Previously overwritten source images cannot be recovered. Alarm type is sampled when the image is saved and may lag the source event. Identical event timestamps are deduplicated. Clear history deletes all archive rows; the current source image can be imported again on restart.

## Entities

- sensor.door_viewer_events_24h
- sensor.door_viewer_events_72h
- sensor.door_viewer_storage_size
- sensor.door_viewer_last_event
- number.door_viewer_retention_hours
- button.door_viewer_clear_history

## Testing

Python syntax and JavaScript syntax checked. Live Home Assistant installation, API calls and actual camera event delivery have not been tested in the development environment. Check Home Assistant logs if installation fails. The integration uses Home Assistant's image async_get_image API.

For shared corridors, ensure the recording scope, access and retention comply with applicable privacy requirements. Use HTTPS for remote access.

## Upgrade from 0.1.1

Remove the old `/local/door-viewer-registry-card.js` dashboard resource before restarting. Existing configuration and database are retained.

## Publishing

Before uploading, set `documentation`, `issue_tracker` and `codeowners` in `custom_components/door_viewer_registry/manifest.json` to your actual GitHub repository and username. Create a public repository and a release tagged `v0.1.3`. The release source tree must contain `hacs.json` and `custom_components` at its root.
