# Checking before a push
Hook: check-before-push
Version: 1
Event: before-push
Summary: Run the file-cap prove before a push, so an over-cap file is named before the push carries it.

gameright prove file-cap
