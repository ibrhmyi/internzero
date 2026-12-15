# Fictional persona: Rowan Vale

See what internzero gives Rowan, a fictional CS student interested in developer tools and testing.
No agent account or résumé needed.

1. Start with [Rowan's profile](profile.md): confirmed facts, interests, and availability.
2. Open the [ready queue](today.md): each entry has a dated signal, an address source and
   confidence label, and a short note. The proof is an idea, not work Rowan claims to have done.
3. Read the [funnel card](funnel.md): a draft marked READY is not a send. All the counts are fictional.

The [company inputs](companies.json) use reserved example domains. Address sources and confidence
labels illustrate the format; they aren't evidence about real inboxes. Nobody was contacted.

## Replay the demo

From the **root of a source checkout**, with Python 3.10 or newer:

```sh
python3 -m examples.persona.demo
python3 -m examples.persona.demo --show queue
python3 -m examples.persona.demo --show card
```

The first command runs the terminal replay shown in the [GIF](demo.gif); the other two print
the queue and funnel card.
The replay starts from prepared drafts and a fixture review verdict, then runs the real READY
gate in a temporary workspace. It doesn't touch your `~/.internzero/` or use the network.
The token estimate describes the fixture input, not model usage or time to onboard.

For a separate host-agent walkthrough with a founder's-eye review, see the [fictional Devin run](live/README.md).
It used fixtures, not live research, and isn't a Claude Code install test.

Ready to try your own startup? Follow the [install guide](../../docs/install.md).
