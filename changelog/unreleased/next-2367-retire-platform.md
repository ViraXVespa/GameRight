bump: patch
ship: yes
kind: fixed

`gameright sweep retire-verify` and `retire-act` read the process table on macOS and Windows (issue #2367). Consumer references written as Windows paths now disqualify a candidate (issue #2377). The real-install judge test now checks the judge on either `prove deps` verdict, so it holds when CI skips installing ffmpeg and tesseract.
