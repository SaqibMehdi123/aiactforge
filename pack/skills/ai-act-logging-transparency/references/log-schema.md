# Log schema and transparency register (combined template)

## Event log header (CSV)

```csv
event_id,timestamp_utc,system_id,component,model_version,input_ref,output_ref,confidence,oversight_action,oversight_actor
```

Rules: timestamps carry UTC offsets; input_ref is a pointer (not raw
personal data); oversight_action takes approve/override/reject;
retention at least six months for both provider and deployer portions;
logs are protected against unauthorised modification.

## Transparency register

| Field | Content |
| --- | --- |
| `system` | register row |
| `interaction` | none / direct with persons / via interface |
| `synthetic_outputs` | image, audio, video, text, none |
| `deepfake_resemblance` | yes/no - content resembling real persons or entities |
| `emotion_biometric` | emotion recognition, biometric categorisation, no |
| `mechanism` | banner, metadata, watermark, disclosure screen |
| `evidence` | sample or screenshot proving it works |

Every row with synthetic outputs or deepfake resemblance must name
its marking mechanism and link a marked sample.
