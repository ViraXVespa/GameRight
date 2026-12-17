"""The flags adapter's principal derivation (F4 on #951): whose
flags count as the principal's is the deployment's declaration,
never a shipped default. With nobody declared, a flag raised by
any person is an ordinary flag; with the person declared as the
deployment's principal, the same flag carries principal_flag.
"""

import unittest

from gameright.signal.adapters import FlagsAdapter
from gameright.signal.sources import FixtureFlags, FlagRecord

T0 = 1_800_000_000.0


def raised_events(adapter, source):
    adapter.poll(T0)  # baseline: flags already standing are not movement
    source.set([FlagRecord(flag_id="F-1", person="Vira", subject="case 12", raised_at=T0)])
    return adapter.poll(T0 + 60)


class FlagsAdapterPrincipalTest(unittest.TestCase):
    def test_no_principal_declared_no_principal_flag(self):
        source = FixtureFlags()
        events = raised_events(FlagsAdapter(source), source)
        self.assertEqual([e.type for e in events], ["flag.raised"])
        self.assertIs(events[0].refs["principal_flag"], False)

    def test_declared_principal_flagged(self):
        source = FixtureFlags()
        events = raised_events(FlagsAdapter(source, principal_persons=("Vira",)), source)
        self.assertEqual([e.type for e in events], ["flag.raised"])
        self.assertIs(events[0].refs["principal_flag"], True)
        # The person rides in the payload, as data.
        self.assertEqual(events[0].refs["person"], "Vira")


if __name__ == "__main__":
    unittest.main()
