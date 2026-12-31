# Programs, files and paths

For an adapter that runs a program, reads files or deletes them.

The two rules in `ddd-backend`'s `references/adapters.md` hold here too. `Command::output()` waits for
good, so a tool that hangs hangs the caller, and a status query (`--help`, a process list) is no safer
than a long job. Run it through one shared helper that kills the child at the limit and returns a
timeout error: `capped.rs`, beside this file. Test the helper with a script that never exits.
Clippy refuses the calls that wait, but not a read of the output of a program started with `spawn()`,
which needs a limit too.

- Only `ErrorKind::NotFound` means a file is absent. `read_to_string(path).unwrap_or_default()`
  and `.ok()` also turn a denied permission or invalid UTF-8 into "no file", so the code goes
  on with defaults the user never chose. Match `NotFound` for the default, return every other
  error, and test a file that exists but cannot be read. The caller does not undo this by
  turning that error into a skip: a unit whose input cannot be read is refused and reported,
  not left out of a run that then reports success. A skipped unit looks the same as one
  with nothing to do.
- A guard or a verifier fails closed. When a check that protects something (the user's files
  are unchanged, a download matches its digest) cannot read what it checks, a path it cannot
  stat or a folder it cannot list, it reports a change or refuses. It never reports a pass.
  An `Err` that becomes "unchanged" is how a guard reports that it protected files it never
  looked at.
- A path built from an outside value is checked before anything is deleted through it. A
  commit id, a tag or a name read from a remote or a file is matched against the exact shape
  it must have (64 lowercase hex digits, a known tag pattern) before it is joined onto a
  folder. An empty string, `.`, `..` or a `/` collapses the join to the parent, so a removal
  meant for `cache/<emulator>/<commit>/` takes the whole `cache/<emulator>/`. A value that fails
  the check is an error naming it, never a folder to remove.
