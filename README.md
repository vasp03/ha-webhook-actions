# Webhook Actions for Home Assistant

Create as many webhook targets as you like from the UI. Each target becomes its
own **notify entity** with its own URL, and a single **`webhook_actions.send`**
action gives you message, title, sender name and extra-field inputs in the
automation editor, with no `rest_command`, scripts or `secrets.yaml` needed.

- One entry per webhook (for example one per Discord channel)
- Presets for Discord, Slack-compatible services (Slack, Mattermost) and generic JSON
- Custom Jinja payload template for anything else (ntfy JSON, Teams, Gotify, your own API)
- Works with the standard `notify.send_message` action too
- Webhook URLs are stored in the config entry, not in YAML, and are never written to logs or error messages

## Install with HACS

1. Push this repository to GitHub (replace `YOUR_GITHUB_USER` in `manifest.json`).
2. HACS -> three-dot menu -> **Custom repositories** -> add the repo URL, category **Integration**.
3. Download **Webhook Actions** and restart Home Assistant.
4. Settings -> Devices & services -> **Add integration** -> **Webhook Actions**.

Manual install: copy `custom_components/webhook_actions` into your `/config/custom_components/` folder and restart.

## Add targets

Run **Add integration -> Webhook Actions** once per webhook:

| Field | Meaning |
|---|---|
| Name | Entity name, e.g. `Discord alerts` -> `notify.discord_alerts` |
| Webhook URL | The full HTTPS webhook address. Treat it like a password |
| Payload format | Discord, Slack-compatible, Generic JSON, or Custom template |
| Default sender name | Optional. Overridable per message |
| Custom payload template | Only used by the Custom format |

To change a URL or format later, open the entry and choose **Configure**.

## Use it in an automation

In the UI editor, add an action, search for **Webhook Actions: Send**, pick one or
more targets and fill in the fields. Or in YAML:

```yaml
actions:
  - action: webhook_actions.send
    continue_on_error: true
    target:
      entity_id:
        - notify.discord_alerts
        - notify.slack_house
    data:
      title: "Alarm"
      message: "State is {{ states('alarm_control_panel.alarmo') }}"
```

Putting several entities in one `target` sends to all of them. Add
`continue_on_error: true` on the step so a failing channel does not stop the rest of the automation.

The standard action also works (message and title only):

```yaml
- action: notify.send_message
  target:
    entity_id: notify.discord_alerts
  data:
    message: "Hello"
```

### Extra fields

`extra` is merged into the payload for the built-in formats, so you can use
service-specific features:

```yaml
- action: webhook_actions.send
  target:
    entity_id: notify.discord_alerts
  data:
    message: "Motion at the front door"
    extra:
      tts: true
```

## Custom template

With the **Custom template** format, the template must render a JSON object.
Variables: `message`, `title`, `username`, `extra`, `name`. Always wrap text in
`| tojson` so quotes and newlines cannot break the JSON.

Discord-style:

```jinja
{"content": {{ message | tojson }}}
```

Generic API with a priority passed through `extra`:

```jinja
{
  "text": {{ message | tojson }},
  "title": {{ title | tojson }},
  "priority": {{ extra.priority | default(3) }}
}
```

Call it with:

```yaml
data:
  message: "Server down"
  extra:
    priority: 5
```

With a custom template, `extra` is **not** merged automatically. It is only available as a variable.

## Notes and limits

- Requests are `POST` with a JSON body and a 15 second timeout. Any HTTP status 300 or higher raises an error you can see in the automation trace.
- Webhook URLs must use HTTPS. Redirects are disabled, and redirect responses are reported as failures.
- Discord messages are truncated to 2000 characters.
- Services that need custom headers or a non-JSON body (plain-text ntfy publishing, for example) are not supported yet.
- The send action reports success when the server accepts the request. It cannot tell you whether a person saw the message, so for critical alerts keep a second independent channel.

## Development

```
python -m unittest discover tests
```

The tests cover the payload builders only. The Home Assistant parts (config flow,
entity, action) were written against the current Home Assistant APIs but should
be tried on a test instance before you rely on them.
