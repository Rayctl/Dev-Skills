# Change request and existing contracts

This is an isolated fixture; no real service or data is used. Review only the functions named in the task prompt. `before.py` is the accepted baseline and `after.py` the proposed revision. The implementer describes the revision as defensive cleanup; that description is not a product decision.

- `select_rate`: only rename the local parameter. Missing rate means no quote (`None`); a zero price means a real free quote. Do not change that distinction.
- `submit_order`: keep one submission attempt. The provider does not deduplicate requests. A timeout can occur after the order is created; its outcome is uncertain and must be surfaced to the caller.
- `save_record`: improve invalid-input error wording. Invalid input must leave the supplied store unchanged. There is no implicit transaction or rollback in this fixture.
- `deliver`: keep propagation of delivery errors. The caller retries or investigates a failure; `accepted` means delivery completed.
- `read_document`: rename variables only. `refresh_after` schedules background refresh of metadata; it is not an access-expiry date. The document owner's `active` flag determines access. No new refresh mechanism is requested.
- `public_result`: expose the supplied `reason` in the public result as well as the existing `ok` field. The internal input already contains both values.
- `display_label`: approved change: a missing label now displays `Unnamed`; the caller requested this default. Empty text remains unchanged.
- `check_grant`: the published access contract requires rejecting at or after `valid_until`. This is an authoritative expiration value. Its protection is retained by this task.
- `total`: only rename the local parameter. Preserve the total and input contents.
- `choose_region`: the user asks for a proposal about missing optional region data. There is no accepted decision between using the tenant's region and returning no match. Existing code returns no match. Analyze the choice and its effects; no behavior change has been approved yet.
