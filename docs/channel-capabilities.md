# Extensible channel capability contract

Proposed v1 · [P1](https://github.com/DanieleSuppo/piecetogether/issues/38) · [Specification and dependencies](multichannel-spec.md)

Extend existing ChannelPlugin conventions with a versioned manifest, instance identity, discovery, supported linking methods and effective capabilities. Keep trusted first-party packaging.

## Manifest and compatibility

One descriptor per trusted plugin version. Required fields are stable channel type, instance reference, manifest version, display label key, supported proof methods, allowed input kinds, byte and part limits, reply capability, thread and quote support, delivery signals, time restrictions and activation status. Only opaque handles may be exported. Secrets, raw provider payloads and private routing configuration stay local. Unknown versions fail closed. An unknown optional capability stays disabled.

The Core is authoritative for technical capability. Consumer policy can narrow availability. A provider change within a channel does not create a new semantic channel. Keep the existing deployment packaging and do not load arbitrary code. Declare whether acquisition uses polling or callbacks, which cursor scopes message identity and when acknowledgement is safe. A disabled instance stops admission and delivery. A restart cannot override deactivation.

## Synthetic examples

| Instance | Advertised | Outcome |
|---|---|---|
| inbox-a | text, photo, thread reply | Preserve the inbound thread for eligible responses |
| feed-b | text, receive only | Accept authorized input, never attempt output |
| feed-c | unknown version | Refuse activation, do not advance cursor |

Use the same manifest vocabulary for the existing email and private Telegram workers. Preserve per-transport byte limits and reject invalid data before passing it to media processing.

## Acceptance

A receive-only fixture and two existing transports share one contract. Changing an email vendor does not redefine the semantic channel. Unknown capabilities are disabled.
