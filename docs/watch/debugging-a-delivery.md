## Debugging a delivery

`gameright watch verdict --payload FILE --event check_suite` replays
one recorded payload at the core over a throwaway state and prints
what it settles — held, or the event record. Replay a recorded
sequence delivery by delivery to watch the fire happen on the last
one. With `--signature`, the payload's raw bytes are verified against
`$GAMERIGHT_WATCH_SECRET` first.
