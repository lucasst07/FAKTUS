# FAKTUS — Atualização da arquitetura (extração da IC)

## Estrutura

```text
app/
├── main.py
├── core/
│   ├── graph_loader.py
│   ├── orchestrator.py
│   ├── postprocessing.py
│   ├── preprocessing.py
│   └── truth_value.py
├── extraction/
│   └── spacy_extractor.py
└── models/
    └── schemas.py
data/
├── README.md
└── grafo.exemplo.json
requirements.txt
test_local.py
tests/
```

## Instalar (terminal na raiz do projeto)

```powershell
python -m pip install -r requirements.txt
python -m spacy download pt_core_news_lg
```

Coloque o **grafo real** em `data/grafo.json`. Se seu grafo antigo está em
`data/grafo_json.json`, no PowerShell:

```powershell
Copy-Item .\data\grafo_json.json .\data\grafo.json
```

Para testar apenas a estrutura com grafo DEMONSTRATIVO:

```powershell
Copy-Item .\data\grafo.exemplo.json .\data\grafo.json
```

**Atenção:** o grafo demonstrativo é fictício. Nunca interprete seus
resultados como avaliação real de notícias. Substitua pelo grafo da IC.

## Executar

```powershell
python -m uvicorn app.main:app --reload
```

- Endpoint: `POST http://127.0.0.1:8000/verify-news`
- Entrada: `{"content": "Maria publicou uma nota."}`
- Saída: `{"sentenca": "Maria publicou uma nota.", "valor_verdade": 1.0}`
  (exemplo hipotético para o grafo demonstrativo, condicionado à extração).

Teste local (sem iniciar a API):

```powershell
python test_local.py
python test_local.py --texto "Maria publicou uma nota."
python test_local.py --arquivo noticia.txt
```

Testes automatizados (sem modelo linguístico):

```powershell
python -m unittest discover -s tests -v
```

## Comportamento

- O retorno da API possui **exatamente dois campos** (`sentenca`, `valor_verdade`).
- O terminal exibe as sentenças, triplas brutas e pós-processadas, τ de cada
  tripla e o resultado final.
- O valor retornado é a **média de todas as triplas válidas extraídas**.
- Uma tripla válida não encontrada no grafo conta com τ = 0.0.
- Se não houver triplas válidas, o resultado é 0.0 (ausência de evidência,
  não prova de falsidade).
- `triplas_brutas` opcional pode ser passado ao orquestrador para não
  executar a extração outra vez.
- O predicado é exibido para rastreabilidade, mas a fórmula atual usa só
  o sujeito e o objeto: isso é uma limitação metodológica a documentar.

## Melhorias futuras (fora do escopo desta atualização)

1. Rever pré-processamento e compatibilidade da normalização com o grafo:
   `R$`, números, datas, percentuais e entidades compostas.
2. Refinar a extração sintático-semântica para relações equivalentes,
   voz passiva, coordenação, verbos de ligação e argumentos preposicionados.
