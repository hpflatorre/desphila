---
name: analisar-feedbacks-desphila
description: >-
  Analisa arquivos CSV de notas e feedbacks exportados pela extensão DesPhila
  (Moodle/PHILA) para avaliar qualidade pedagógica, legibilidade, personalização,
  estilo autoral e pendências operacionais dos feedbacks escritos por facilitadores.
  Use quando o usuário fornecer um ou mais CSVs `notas-feedbacks-*.csv` do DesPhila
  e pedir diagnóstico, priorização de acompanhamento, caracterização de estilos,
  detecção de erros ou sugestões de orientação aos facilitadores.
---

# Analisar Feedbacks do DesPhila

Skill focada na **metodologia de análise** dos CSVs exportados pelo DesPhila (`notas-feedbacks-*.csv`). Não impõe estrutura fixa de relatório nem formato de apresentação: adapte a entrega ao que o usuário pedir.

## Fluxo de análise

### 1. Inspecionar o CSV com o script auxiliar
Execute o script [inspect_feedbacks.py](./scripts/inspect_feedbacks.py) sobre o(s) CSV(s) fornecido(s) antes de tirar qualquer conclusão:

```bash
python3 .agents/skills/analisar-feedbacks-desphila/scripts/inspect_feedbacks.py \
  --samples /tmp/feedback-samples.txt \
  <caminho-do-csv-1> [caminho-do-csv-2 ...]
```

O script verifica automaticamente:
- **Integridade da coleta:** conta linhas `Pendência de coleta` (`Consulta pendente`) e `Feedback incompleto: leitura pendente`.
- **Separação automático vs. humano:** identifica questionários com feedback automático do Moodle e isola feedbacks escritos por facilitadores (`Feedback da tarefa`, `Feedback do diário`, `Comentário no PDF`).
- **Métricas por turma e atividade:** cobertura, faltantes, mediana de palavras, % multi-parágrafo, mediana do maior bloco contínuo sem quebra, tamanho mediano de frase, % de saudação pelo nome, % de perguntas reflexivas, % de sinais de aprimoramento, similaridade de trigramas (cópia de rubrica/templates), faixa de notas e evolução cronológica (primeira vs. segunda metade das datas).
- **Anomalias operacionais:**
  - entregas avaliadas com nota e `Feedback` vazio (destacando notas abaixo da máxima);
  - entregas enviadas sem avaliação;
  - texto do próprio estudante possivelmente colado no campo de feedback;
  - nome de outro colega da turma na saudação;
  - pares duplicados ou quase idênticos (Jaccard de trigramas ≥ 0,50);
  - finais cortados no meio da frase;
  - indicadores de colagem literal de rubrica ou vocabulário artificial/PT-PT.
- **Amostras literais:** grava amostras curtas, intermediárias e longas de cada turma/atividade no arquivo passado em `--samples`.

### 2. Parar e avisar se a coleta estiver incompleta
Se o script indicar que atividades avaliadas por facilitadores (`Tarefa` ou `Diário`) estão como `Consulta pendente` (0 feedbacks humanos coletados), **pare e informe claramente** quais atividades/turmas ficaram pendentes no DesPhila antes de inferir qualquer resultado sobre elas.

### 3. Ler amostras reais de todas as turmas
Nunca avalie um facilitador apenas pelos números. Leia o arquivo gerado por `--samples` (e inspecione pares/casos sinalizados nas anomalias) para confirmar:
- se um texto curto é superficial ou conciso e preciso;
- se textos parecidos são cópia de rubrica, reaproveitamento acidental ou apenas vocabulário do módulo;
- qual é o **tom e a marca autoral real** de cada facilitador (vocabulário, ritmo, nível de formalidade, pontos fortes genuínos).

### 4. Sintetizar respeitando o escopo pedido pelo usuário
- **Evidência verificável:** cite números exatos do CSV e exemplos reais; nunca invente trechos, notas ou nomes de alunos.
- **Múltiplos módulos:** se o usuário fornecer mais de um módulo (ex.: combinar Módulos 3 e 4 para mapear estilo, mas criticar apenas o Módulo 4), mantenha a separação exata entre os arquivos na coleta de evidências.
- **Críticas construtivas e exemplos:** ao sugerir melhorias ou reestruturações, parta dos pontos fortes reais daquela turma e preserve o tom e as características do autor.
- **Linguagem:** use português do Brasil claro, direto e natural — evite chavões motivacionais, superlativos artificiais ou frases de efeito.
- **Formato de saída:** siga exatamente o formato solicitado pelo usuário (texto direto, lista de pendências, orientações individuais, documento, slides etc.), sem impor seções ou layouts não pedidos.

## Verificação antes de responder
- Conferir se toda contagem citada bate com a saída do `inspect_feedbacks.py`.
- Conferir se os feedbacks automáticos de questionários não foram misturados às métricas dos facilitadores.
- Conferir se eventuais pendências de coleta (`Consulta pendente`) foram reportadas explicitamente.
