# Preserve drafts during scaffold creation

The CLI creates a template only when its destination is free. In the old implementation, another
writer could create a draft after the CLI checked for absence. Opening that path in write mode
then replaced the draft. Python's exclusive creation mode (`"x"`) checks and reserves the final
path in one operation. The CLI counts a competing creation as an existing file.

Run the checks from this directory with TLC 1.7.4 and Lean 4.19.0:

```sh
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -config Scaffold.cfg Scaffold.tla
java -cp "$TLA2TOOLS_JAR" tlc2.TLC -workers 1 -config ScaffoldLegacy.cfg Scaffold.tla
lean -DwarningAsError=true Scaffold.lean
```

TLC reaches four distinct states in the exclusive-create model. The legacy configuration should
exit with code 12 and report a `DraftPreserved` violation after observing the empty path, seeing
the competing writer create its draft, and overwriting it.

Lean proves that an exclusive create preserves any existing value for any payload type. To see
the proof fail, copy the file and change the `some existing` branch to return `some template`.

The model abstracts one artifact path and a competing creation. The proof checks the abstract
create operation. The repository's Python regression exercises the actual CLI with a competing
write just before it opens the destination.
