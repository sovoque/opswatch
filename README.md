# Opswatch

An order may look fine in a sales dashboard while it has been sitting in production for a week. This small event-replay monitor checks whether paid orders have shipped and whether shipped orders have been delivered within a configured service window.

```sh
python3 opswatch.py examples/orders.ndjson --as-of 2026-01-10T00:00:00Z
python3 -m unittest discover -s tests -v
```

The example intentionally returns exit code 1 and reports overdue orders and a delivery without a matching shipment. See the [generated report](examples/report.json). Exit 0 means no findings, and exit 2 means invalid input.

The input is newline-delimited JSON with an event ID, order ID, event type and offset-aware timestamp. Events are deduplicated by ID, conflicting IDs fail closed, and replay uses an explicit observation time rather than the machine clock. Future events are excluded. The default 72-hour shipping and 168-hour delivery windows are illustrative, configurable elapsed-hour thresholds, not industry standards.

This example covers single-payment, single-shipment orders and full refunds. It does not model partial fulfilment, partial refunds, business calendars, cancellations or carrier exceptions. Equal timestamps use a documented lifecycle ordering in the source. A production adapter must account for source completeness and those missing domain states before treating a finding as an actionable incident.

No network calls, LLM provider or customer data. Python 3.11+, standard library only.
