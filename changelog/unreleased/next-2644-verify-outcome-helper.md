bump: patch
ship: yes
kind: fixed

The verification assignment specimens (issue #2644) stand callable again. Their seed helper in `test_domainverify_6.py` was named `_outcome` — `unittest`'s own per-run state, which `TestCase.run()` assigns on the instance before each test, shadowing the method for the whole run — so every specimen that recorded an outcome errored with `TypeError: '_Outcome' object is not callable` instead of judging its substance, and the class stood green only where it skipped for want of a Postgres server. The helper is renamed `_record_outcome` at its definition and every call site in `test_domainverify_6.py` and its crank part `test_domainverify_7.py`; no assertion changes, and the product's `verifications.record_outcome` is untouched. The family's other modules were read whole in the same act and stand unaffected.
