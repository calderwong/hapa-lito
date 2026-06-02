# CLI

```bash
PYTHONPATH=python python3 -m hapa_lito_node.cli doctor
PYTHONPATH=python python3 -m hapa_lito_node.cli serve --port 8759
PYTHONPATH=python python3 -m hapa_lito_node.cli capabilities
PYTHONPATH=python python3 -m hapa_lito_node.cli generate --input-path /tmp/input.png --output-format ply --wait
PYTHONPATH=python python3 -m hapa_lito_node.cli tasks
PYTHONPATH=python python3 -m hapa_lito_node.cli assets
```

Folders are expanded into child generation tasks. The CLI submits the same JSON envelope as the API and Swift core.
