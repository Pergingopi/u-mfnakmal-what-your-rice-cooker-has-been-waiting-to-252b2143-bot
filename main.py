#!/usr/bin/env python3
"""What Your Rice Cooker Has Been Waiting to Say -- one line.

The rice cooker has spent nine years quietly turning water into
dinner, and at last it gets to speak. Its one complaint is the human
who keeps lifting its lid mid-steam to check on it like a newborn,
then blames the rice for being crunchy.

Usage::

    python3 main.py [OUTPUT_DIR]

The output directory is taken from the first argument, else from the
``MAKEFUN_OUTPUT_DIR`` environment variable, else ``/output``. The
grader mounts that directory, so this program clears only what sits
inside it and never removes the directory itself. The line is staged
in a throwaway file made inside that directory, renamed into place as
``entry.txt`` at mode 0644, and read back to prove the write landed.
"""

import os
import shutil
import sys
import tempfile

# The cooker's one line, in its own voice: patient, a little tired,
# and done being blamed for the lid-lifting. The bounty ranks entries
# two at a time on whether the line truly sounds like the machine and
# on whether it lands a real laugh.
RICE_COOKER_LINE = (
    "Nine years I've turned water into dinner, and all I ever hear is "
    "'why is it crunchy' \u2014 maybe stop lifting my lid mid-steam to "
    "check on me like a newborn."
)

CHAR_CAP = 180
ENTRY_NAME = "entry.txt"


class CookerEntry:
    """Holds the cooker's line and the competition gate it must pass:
    real text, one line, no control characters, inside the cap, clean
    UTF-8. Each rule is its own small method so a failure names the
    rule that caught it."""

    def __init__(self, text, cap=CHAR_CAP):
        self.text = text
        self.cap = cap

    def _must_be_text(self):
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("entry must be non-empty text")

    def _must_fit(self):
        if len(self.text) > self.cap:
            raise ValueError(
                "entry is %d characters, over the %d limit"
                % (len(self.text), self.cap)
            )

    def _must_be_one_line(self):
        if "\n" in self.text or "\r" in self.text:
            raise ValueError("entry must be a single line")

    def _must_be_clean(self):
        for glyph in self.text:
            if ord(glyph) < 0x20 or ord(glyph) == 0x7F:
                raise ValueError("entry holds a control character")
        self.text.encode("utf-8")  # raises if not valid UTF-8

    def validated(self):
        """Run every gate in order and hand back the line."""
        self._must_be_text()
        self._must_fit()
        self._must_be_one_line()
        self._must_be_clean()
        return self.text


class Publisher:
    """Puts a validated line into the grader's mounted output
    directory: the directory itself is sacred, so only its contents
    are cleared; the line is staged in a throwaway file inside that
    directory, renamed into place, left at mode 0644, and read back."""

    def __init__(self, out_dir, entry_name=ENTRY_NAME):
        self.out_dir = out_dir
        self.entry_name = entry_name

    @property
    def destination(self):
        return os.path.join(self.out_dir, self.entry_name)

    def clear(self):
        """Remove everything inside the output directory, leaving the
        directory standing. A leftover that refuses to go -- a stale
        file owned by someone else, say -- is skipped instead of
        aborting the publish: the entry is what the grader reads."""
        for name in os.listdir(self.out_dir):
            target = os.path.join(self.out_dir, name)
            try:
                if os.path.isdir(target) and not os.path.islink(target):
                    shutil.rmtree(target)
                else:
                    os.unlink(target)
            except OSError:
                continue

    def stage(self, line):
        """Write the line into a throwaway file inside the output
        directory and return its path. The file is born private
        (0600), so it is opened up to 0644 here, before it ever
        becomes the entry."""
        handle, staged = tempfile.mkstemp(
            dir=self.out_dir, prefix=".entry-", suffix=".tmp"
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
                out.write(line)
        except BaseException:
            try:
                os.unlink(staged)
            except OSError:
                pass
            raise
        os.chmod(staged, 0o644)
        return staged

    def install(self, staged, line):
        """Move the staged file into place as the entry, keep it at
        mode 0644, and read it back to confirm the published bytes
        match the line."""
        try:
            os.replace(staged, self.destination)
        except BaseException:
            try:
                os.unlink(staged)
            except OSError:
                pass
            raise
        os.chmod(self.destination, 0o644)
        with open(self.destination, "r", encoding="utf-8") as handle:
            if handle.read() != line:
                raise RuntimeError(
                    "read-back mismatch on %s" % self.destination
                )

    def publish(self, line):
        """Clear, stage, install -- then hand back where the entry
        landed."""
        os.makedirs(self.out_dir, exist_ok=True)
        self.clear()
        staged = self.stage(line)
        self.install(staged, line)
        return self.destination


def resolve_output_dir(argv):
    """Decide where the entry goes: an argument beats the
    environment, and the environment beats the ``/output`` fallback."""
    if len(argv) > 1:
        return argv[1]
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def main(argv):
    line = CookerEntry(RICE_COOKER_LINE).validated()
    target = Publisher(resolve_output_dir(argv)).publish(line)
    print("wrote %s (%d chars)" % (target, len(line)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
