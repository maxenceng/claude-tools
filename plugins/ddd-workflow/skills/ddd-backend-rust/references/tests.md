# Tests

- **Ports are faked by hand** with an in-memory implementation of the trait, defined once
  in the context's `tests` support module and reused. Do not use `mockall`
  expectations for a port with state. A fake that stores what was saved shows what was
  saved, where an expectation only shows that `save` was called.
- **A fake proves the engine, not the program behind the port.** When a port drives an
  external program (a spawned binary, a sandbox, a display server), a criterion about what
  that program does is ticked only after a run against the real one, recorded where the
  review can see it. Fakes model what you believed the program does: in one project, seven
  failures passed every fake and showed up only on the first real runs (a window-close
  request lost on disconnect, environment variables the sandbox overwrote, a folder link
  the program wrote through). Each one found this way gets a fake that reproduces it and a
  test that fails without the fix.
- **Helpers shared across crates' tests go in a dev-only workspace crate** (`<project>-testkit`),
  not in a feature-gated module of a production crate. Then production code cannot reach them,
  and a source scan kept there runs from outside the crates it scans. A test in the testkit
  reads every `Cargo.toml` and fails when one names it outside `[dev-dependencies]`.
- **A test that runs a script it wrote writes the script from a child process.** If the test
  writes the file with `fs::write` and then makes it executable, its process holds a write
  handle. A `fork` on another test thread inherits that handle until its child execs, and an
  exec of the script in that window fails with "text file busy" (ETXTBSY). Usually the exec
  happens inside the code under test, where the test cannot retry it. Pipe the bytes to
  `/bin/sh -c 'cat > "$1" && chmod 755 "$1"' sh <path>` through one testkit helper, and add a
  source scan that fails on an executable mode set anywhere else in test code. In one
  project, in-process writes gave 65–77 ETXTBSY per round of 2400 runs on 8 threads, and
  child-process writes gave none. Per-file locks only serialise one test binary.
