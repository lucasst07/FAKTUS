"""Orquestra triplas da notícia completa, sem agrupamento por sentenças.

Imprime texto, triplas brutas, pós-processadas, τ individual e τ médio.
Mantém o contrato existente: verificar_sentenca() -> (tau_final, texto_original).
Sem normalização antes de consultar os identificadores do grafo.
"""

from typing import Any

from app.core.postprocessing import pos_processar_triplas
from app.core.truth_value import calcular_valor_verdade
from app.extraction.spacy_extractor import extrair_triplas
from app.extraction.spacy_extractor import extrair_triplas_do_trecho
from app.models.analise import TriplaAvaliada

def _mostrar_resultado(quantidade: int, tau: float, texto: str) -> None:
    print("========== RESULTADO FINAL ==========", flush=True)
    print(f"Total de triplas verificadas: {quantidade}", flush=True)
    print(f"Valor de verdade médio: {tau:.3f}", flush=True)
    print(f"Notícia: {texto}", flush=True)

def verificar_por_sentenca(
    grafo: Any,
    texto: str,
    nlp: Any,
    *,
    detalhes: list[TriplaAvaliada] | None = None,
) -> dict:
    """Verifica as triplas de cada sentença e retorna o resultado para a API.

    grafo: grafo de conhecimento usado para calcular o valor de verdade (τ).
    texto: notícia completa recebida do frontend.
    nlp: modelo spaCy já carregado na inicialização da API.
    detalhes: lista opcional fornecida pelo main.py. Quando recebida, é
        preenchida com as triplas avaliadas para posterior gravação no SQLite.

    Retorna um dicionário com o texto de cada sentença, seu τ médio e os
    motivos de descarte registrados quando nenhuma tripla pôde ser avaliada.
    """
    print("\n========== TEXTO COMPLETO ==========", flush=True)
    print(texto, flush=True)

    # O spaCy analisa a notícia inteira uma única vez. O documento resultante
    # contém os tokens, as dependências sintáticas e os limites das sentenças.
    doc = nlp(texto)

    # Esta lista pertence à notícia inteira, por isso é criada antes do laço.
    resultados = []

    # Cada item de doc.sents é um trecho do documento já analisado pelo spaCy.
    for sentenca in doc.sents:
        if not sentenca.text.strip():
            continue

        # A numeração do terminal acompanha a ordem das sentenças na resposta.
        numero = len(resultados) + 1
        print(f"\n========== SENTENÇA {numero} ==========", flush=True)
        print(sentenca.text, flush=True)

        # 1. Extrai as triplas [sujeito, relação, objeto] da sentença atual.
        brutas = extrair_triplas_do_trecho(sentenca)
        print(f"\n[1] Triplas extraídas: {len(brutas)}", flush=True)
        for i, tripla in enumerate(brutas, start=1):
            print(f"  Tripla {i}: {tripla}", flush=True)

        # O pós-processamento seleciona as triplas que seguem para o grafo.
        validas = pos_processar_triplas(brutas) if brutas else []

        # Registra em qual etapa a sentença ficou sem triplas para avaliar.
        descartes = []
        if not brutas:
            descartes.append("Nenhuma tripla foi extraída desta sentença.")
        elif not validas:
            descartes.append("Nenhuma tripla passou pelo pós-processamento.")

        print("\n[2] Verificação no grafo", flush=True)

        # A lista de valores recomeça a cada sentença para calcular a média local.
        valores = []

        for i, (sujeito, relacao, objeto) in enumerate(validas, start=1):
            # O cálculo atual de τ consulta os nós de sujeito e objeto.
            # A relação é preservada na tripla exibida e armazenada.
            tau = calcular_valor_verdade(grafo, sujeito, objeto)
            valores.append(tau)
            tripla = (sujeito, relacao, objeto)

            # O main.py fornece uma lista inicialmente vazia. O teste "is not None"
            # permite inserir a primeira tripla e reaproveitar o τ já calculado.
            if detalhes is not None:
                detalhes.append(
                    TriplaAvaliada(
                        sentenca=sentenca.text,
                        tripla=tripla,
                        valor_de_verdade=tau,
                    )
                )

            print(f"  Tripla {i}: {tripla} | tau = {tau:.2f}", flush=True)

        # Um τ igual a 0.0 participa da média. Se a lista estiver vazia,
        # None representa ausência de avaliação e aparece como null no JSON.
        tau_medio = sum(valores) / len(valores) if valores else None

        print(f"\n[3] Resultado da sentença {numero}", flush=True)
        if tau_medio is None:
            print(f"  {descartes[0]}", flush=True)
            print("  tau medio: sem triplas para avaliar", flush=True)
        else:
            print(f"  Triplas avaliadas: {len(valores)}", flush=True)
            print(f"  tau medio: {tau_medio:.2f}", flush=True)

        # Inclui a sentença completa na resposta, mesmo quando τ é nulo.
        resultados.append({
            "sentence": sentenca.text,
            "tau_medio": tau_medio,
            "discarded": descartes,
        })

    # Fora do laço, retorna todas as sentenças na ordem original.
    # O main.py usa a lista "detalhes" para salvar a análise no SQLite.
    print(f"\nTotal de sentenças analisadas: {len(resultados)}", flush=True)
    return {"sentencas": resultados}

def verificar_sentenca(
    grafo: Any,
    sentenca: str,
    nlp: Any = None,
    triplas_brutas: list | None = None,
) -> tuple[float, str]:
    """Recebe a notícia completa; retorna (τ médio, texto original).

    triplas_brutas permite testar a verificação sem executar o spaCy.
    Triplas válidas sem ligação no grafo entram na média com τ = 0.0.
    """
    texto_completo = sentenca
    print("\n========== TEXTO COMPLETO ==========", flush=True)
    print(texto_completo, flush=True)

    if triplas_brutas is None:
        if nlp is None:
            raise ValueError("O modelo spaCy (nlp) é obrigatório sem triplas_brutas.")
        triplas = extrair_triplas(texto_completo, nlp)
    else:
        triplas = list(triplas_brutas)  # corrigida atribuição de triplas_brutas

    print("\n========== TRIPLAS EXTRAÍDAS ==========", flush=True)
    for i, tripla in enumerate(triplas, start=1):
        print(f"Tripla {i}: {tripla}", flush=True)
    print(f"Total de triplas extraídas: {len(triplas)}", flush=True)

    if not triplas:
        print("Nenhuma tripla foi extraída.", flush=True)
        _mostrar_resultado(0, 0.0, texto_completo)
        return 0.0, texto_completo

    # Apenas validação/limpeza leve definida em postprocessing.py.
    triplas = pos_processar_triplas(triplas)
    print("\n========== TRIPLAS PÓS-PROCESSADAS ==========", flush=True)
    for i, (sujeito, relacao, objeto) in enumerate(triplas, start=1):
        print(f"Tripla {i}: [{sujeito}, {relacao}, {objeto}]", flush=True)

    if not triplas:
        print("Nenhuma tripla válida após o pós-processamento.", flush=True)
        _mostrar_resultado(0, 0.0, texto_completo)
        return 0.0, texto_completo

    print("\n========== VERIFICAÇÃO NO GRAFO ==========", flush=True)
    soma_tau = 0.0
    for sujeito, relacao, objeto in triplas:
        # Consultar diretamente: NÃO normalizar os nomes das entidades.
        tau = calcular_valor_verdade(grafo, sujeito, objeto)
        print(f"Tripla: [{sujeito}, {relacao}, {objeto}] | tau = {tau:.2f}", flush=True)
        soma_tau += tau

    tau_final = soma_tau / len(triplas)
    _mostrar_resultado(len(triplas), tau_final, texto_completo)
    return tau_final, texto_completo
