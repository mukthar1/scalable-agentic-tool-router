# Scalable Agentic Tool Router

**Almukthar S** · Datazoic AI Engineer assignment

[Design report](Almukthar_S_Datazoic.pdf) · [Download ZIP](https://github.com/mukthar1/scalable-agentic-tool-router/raw/refs/heads/main/Almukthar_S_Bounded_Agent.zip) · [Chat checks](checks.txt) · [Distinct operations](stress.csv) · [Repeated connectors](results.csv)

I started with one failure case. If ten services offer an operation called “send invoice”, a shortlist can fill up with ten versions of the same action. A second problem appears when one service offers several similar actions. Sending an invoice and explaining how to send one need very different permissions. This project tests both problems separately.

## Run the demo

```sh
git clone https://github.com/mukthar1/scalable-agentic-tool-router.git
cd scalable-agentic-tool-router
```

Clone the repository or extract the project ZIP. Open a terminal in the folder containing agent.py. Python 3.12 is enough. No API keys or package installs are needed for the offline demo.

```sh
python demo.py
```

Open the printed loopback URL if the browser does not open automatically. The page shows the selected route, result, elapsed time and up to five candidates. This is a single-user simulation. Use sample data only. Browser tabs share one in-memory session until the process stops. Press Ctrl+C to exit.

For a persistent terminal session use `python agent.py --trace`. Draft details are stored in plaintext in demo.db. Use `python agent.py --db :memory:` for a disposable session. On Windows, replace `python` with `py -3` if needed. VS Code also has a **Browser demo** task under Terminal → Run Task.

## A walkthrough

1. Enter **Send an invoice for $50 to**. The agent asks for an address.
2. Enter **alex@example.com**. Check the amount, recipient and reference.
3. Enter **confirm** followed by a space and the reference shown. Repeat that message. Only the first confirmation changes the draft to sent.
4. Ask **What happened to my last request?** The latest event is the blocked replay. The original simulated send remains recorded.
5. Ask **How do I delete an invoice?** The answer cites INV-02. The demo only supports cancelling pending drafts.
6. Compare **How much did we sell last month?** with **Show net sales in EUR last month**. The fixture contains USD 175 gross and EUR 90 net in separate ledgers. No exchange rate is applied.
7. Ask **Are there active disputes for user_123?** Then try user_456 (none) and user_999 (unlinked).

## Reproduce the evaluation

```sh
python -m unittest -v
python evaluate.py
python benchmark.py
python stress.py
```

The first command runs 21 tests including transaction rollback, restart, replay, isolation and the local model HTTP contract. The second checks 24 scripted turns using expected text fragments and draft state. The last two regenerate the ranking CSVs. Rank zero means the target missed the first five.

| Catalog at 5,000 entries | Description search | Grouped descriptions | Fusion | Diversified shortlist |
|---|---:|---:|---:|---:|
| Repeated services | 23/35 | 31/35 | 33/35 | 33/35 |
| Distinct operation IDs | 25/35 | N/A | 21/35 | 31/35 |

The repeated-service baseline scores an exact connector ID. After grouping, the target is an operation family. A family hit still requires account selection. The second experiment keeps distinct IDs throughout and uses synthetic verb, domain and object combinations. Only ten target classes are probed. Both experiments use the same development prompts, including prompts that informed retrieval design. Neither measures live model quality. See [timings](metrics.txt) and [stress results](stress.txt).

## How it works

- **routing.py** stores 60 illustrative payment operations and two internal tools. Its inverted index uses BM25-style scoring. **retrieval.py** builds sparse vectors from 21 manually defined word contexts. It combines cosine and lexical ranks with reciprocal rank fusion, then interleaves descriptions, names and fused results without duplicates. The vectors are domain features, with no pretrained encoder.
- **agent.py** implements three payment workflows and two internal tools. Explicit offline rules handle help, reports, disputes and draft turns. Other requests use lexical selection with a margin check. The model path uses the diversified shortlist. **contracts.py** validates invoice syntax and computes sales in integer minor units.
- **guides.json** provides seven local reference passages. Offline answers quote the retrieved passage. Optional model output is accepted only if it matches a source sentence. **system.search** reads catalog entries or the current actor’s events.
- **importer.py** inventories nested Postman request names and verbs without executing scripts. Run `python importer.py sample.postman_collection.json` on a sanitized collection. No collection was included with the brief. Imported entries stay disabled until reviewed.
- **demo.py** serves the chat page on loopback. The simulator has one demo account. The multi-service grouping and binding helpers are exercised separately in the benchmark and tests.

## Optional model run

Start an OpenAI-compatible local server at `http://127.0.0.1:11434/v1/chat/completions`. Set the AGENT_MODEL environment variable to the model name served locally (default `local`). Run `python agent.py --model --trace` or `python evaluate.py --model`. Requests send the query and candidate cards to that local server. The model selects one ID. It cannot supply executable code or bypass draft confirmation. The adapter was checked with an HTTP stub. No live inference results are reported.

## Limits

Only the three sample workflows and two internal tools execute. All amounts, cases and invoice transitions are simulated. The grammar covers a limited set of expressions and one primary intent per turn. Reports use the host date and the preceding calendar month. Only USD invoices and USD or EUR reports are supported. Production deployment needs provider-specific schemas, authenticated users, durable dispatch and reconciliation. The report describes how I would add them.
