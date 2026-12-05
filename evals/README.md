# Skill checks

Run `python3 -m unittest discover -s evals -v`. The suite runs offline and checks skill
frontmatter, trigger examples, draft-only instructions, absence of known mail-server probing
primitives, and the local workspace's Git boundary.

The trigger tests match example phrases from the installable descriptions, with positive
and negative prompts. They check discoverable metadata, not how a live host routes prompts.
The Git test uses a temporary local bare repository, not an external remote.
