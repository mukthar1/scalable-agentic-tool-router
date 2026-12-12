# Scalable Agentic Tool Router

**Almukthar S** · Datazoic AI Engineer assignment

Bounded Agent explores how to select up to five candidate tools from a large catalog. The project includes a local payments simulator, document lookup, request history and two retrieval experiments.

- [Read the design report](Almukthar_S_Datazoic.pdf)
- [Download the Python project](https://github.com/mukthar1/scalable-agentic-tool-router/raw/refs/heads/main/Almukthar_S_Bounded_Agent.zip)

Extract the ZIP and open the `bounded-agent` folder. With Python 3.12, run:

```sh
python demo.py
```

The offline demo uses sample data and requires no credentials. To reproduce the checks and benchmarks, run the following from the same folder.

```sh
python -m unittest -v
python evaluate.py
python benchmark.py
python stress.py
```

The README inside the archive explains the experiments, assumptions and optional local model setup.
