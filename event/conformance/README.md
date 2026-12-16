# Conformance fixtures of the event family

`negative/` holds events that `event/schema.json` must refuse. Each departs from [`../examples/minimal_event.json`](../examples/minimal_event.json), which the schema accepts, by one change, so a refusal can only come from that change. `scripts/validate_schemas.py` checks that each is refused.

| File | The change |
|---|---|
| `no-id.json` | The event has no `id`. |
| `id-not-uuid.json` | The `id` is not a UUID (`evt_1`). |
| `objectType.json` | The object names its type `objectType`, as before `type`. |
| `actor-objectType.json` | The actor names its type `objectType`. |
| `object-name.json` | The object has a `name`, which is written `bdm:name` in its `extensions`. |
| `misspelled-key.json` | `context.extensions` has `bdm:respone_id`, a `bdm:` key BDM does not define. |
| `no-prefix.json` | `context.extensions` has `run_id`, a key with neither prefix. |
| `underscore-prefix.json` | `context.extensions` has `bdm_run_id`, a key with neither prefix. |
| `custom-upper.json` | `object.extensions` has `custom:Volume`; a `custom:` name is in lowercase letters, digits, and underscores. |
| `custom-empty.json` | `object.extensions` has `custom:`, with no name. |
| `wrong-type.json` | `object.extensions` has `bdm:index_in_trial` as a string (`"1"`). |
| `runtime-id.json` | `context.extensions` has `bdm:runtime_id`, renamed `bdm:run_id`. |
| `session-id.json` | `context.extensions` has `bdm:session_id`, renamed `bdm:session_uuid`. |
| `key.json` | `result.extensions` has `bdm:key`, renamed `bdm:key_name`. |
| `RuntimeInstance.json` | The object's type is `bdm:RuntimeInstance`, renamed `bdm:Run`. |
| `response-id-in-result.json` | `result.extensions` has `bdm:response_id`, which goes in `context.extensions`. |
| `feedback-kind.json` | `object.extensions` has `bdm:feedback_kind`, replaced by `bdm:feedback_description`. |
| `locale.json` | `context.extensions` has `bdm:locale`; a change of language is recorded on a `bdm:LocaleSwitch`. |
| `option-index.json` | `object.extensions` has `bdm:option_index`, which BDM does not define. |
| `consent-declined.json` | The verb is `bdm:consent_declined`, which BDM does not define; a declined consent is `bdm:declined`. |
