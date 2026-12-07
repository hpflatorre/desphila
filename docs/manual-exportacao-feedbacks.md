# Manual: exportar feedbacks de um módulo e analisar com IA

Guia prático para supervisores e facilitadores exportarem os feedbacks de um módulo pelo DesPhila e processarem o arquivo em uma IA (Gemini, Claude ou ChatGPT).

> **Privacidade:** o CSV exportado contém nomes e dados acadêmicos de estudantes. Antes de enviar o arquivo a um serviço de IA, observe as normas da sua instituição e, quando necessário, prefira contas corporativas/sem treinamento ou remova identificadores sensíveis.

---

## Parte 1 — Como exportar os feedbacks de um módulo

### 1. Conectar ao PHILA e ao Moodle
1. Abra o Chrome com a extensão **DesPhila** instalada e atualizada.
2. Clique no ícone do **DesPhila** na barra do navegador.
3. Clique em **Conectar**.
   * Se o PHILA ou o Moodle pedir login, entre na sua conta na aba que abrir e clique em **Conectar** novamente até aparecer a confirmação de turmas e atividades prontas.

### 2. Selecionar o módulo e as turmas
1. No popup da extensão, escolha o módulo desejado (por exemplo, `PMMFC003` ou `PMMFC004`) e clique em **Abrir relatório**.
2. Na página do relatório, em **Turmas que serão sincronizadas**, marque as turmas que deseja incluir e clique em **Aplicar seleção de turmas**.

### 3. Escolher o recorte em "Notas e feedbacks"
Role até a seção **Notas e feedbacks** e escolha o recorte em **Exportar do curso ou atividade**:

* **Para exportar o módulo inteiro:** selecione **Curso inteiro (todas as atividades avaliáveis)** (última opção da lista). Isso inclui tarefas, diários e questionários.
* **Atalho mais rápido (somente feedbacks escritos por facilitadores):** se quiser pular os questionários automáticos, selecione individualmente cada **Tarefa** ou **Diário** e exporte um CSV por atividade.

### 4. Coletar e exportar o CSV
1. Clique em **Coletar / retomar pendências** e **mantenha a aba do relatório aberta** durante o processo.
   * A coleta salva o progresso automaticamente a cada consulta.
   * Se aparecer o aviso de **Sessão do Moodle expirada**, faça login novamente pela janela indicada — a extensão retoma do ponto em que parou.
   * Se precisar interromper, clique em **Parar após consulta atual** e depois use **Coletar / retomar pendências** para continuar sem repetir o que já foi salvo.
   * Para descartar um retrato antigo e coletar tudo do zero, use **Nova coleta atualizada** (exporte o CSV atual antes, se quiser guardá-lo).
2. Quando o status mostrar **Rodada finalizada** e **0 pendências de consulta**, clique em **Exportar notas e feedbacks CSV**.
3. O navegador salvará um arquivo no padrão `notas-feedbacks-<MODULO>-<recorte>.csv` (codificação UTF-8 com BOM, separado por ponto e vírgula `;`).

### 5. Conferência rápida antes de analisar
Antes de enviar o CSV para a IA, confira se o status na tela marcou **Rodada finalizada**. Se o arquivo ainda tiver linhas com `Tipo de registro = Pendência de coleta` ou `Cobertura / observações = Consulta pendente`, volte ao relatório e clique em **Coletar / retomar pendências** até zerar as pendências antes de exportar novamente.

---

## Parte 2 — Prompt pronto para processar os feedbacks com IA

Anexe o arquivo `.csv` exportado no **Gemini**, **Claude** ou **ChatGPT**, cole o prompt abaixo e, na última linha, diga apenas em que formato quer receber a resposta (por exemplo: resumo no chat, tabela comparativa, orientações individuais por turma etc.).

```text
Você vai analisar os feedbacks escritos por facilitadores em um módulo do curso de Educação Médica e Preceptoria, exportados pela extensão DesPhila no arquivo CSV anexado.

### 1. Entendimento do CSV (obrigatório antes de analisar)
- O arquivo usa codificação UTF-8 e separador ponto e vírgula (`;`).
- Colunas principais: `Curso`, `Turma`, `ID aluno`, `Aluno`, `Atividade`, `ID atividade`, `Situação`, `Nota atividade`, `Máximo atividade`, `Tipo de registro`, `Feedback`, `Data avaliação`, `Cobertura / observações`.
- **Verifique primeiro se a coleta está completa:** conte ocorrências de `Tipo de registro = Pendência de coleta` ou `Cobertura / observações` com `Consulta pendente` / `leitura pendente`. Se houver atividades humanas pendentes, avise logo no início quais turmas/atividades ficaram incompletas e não conclua nada sobre o que não foi coletado.
- **Separe feedbacks automáticos dos feedbacks humanos:**
  - Feedbacks de `Questionário` (`Feedback específico`, `Feedback geral da questão`, `Avaliação do questionário`) costumam ser textos automáticos do Moodle (poucos textos únicos repetidos centenas de vezes). Confirme isso e exclua esses textos automáticos da avaliação dos facilitadores.
  - Considere como feedbacks humanos os registros de `Feedback da tarefa`, `Feedback do diário` e eventuais `Comentário no PDF` (ignorando linhas `Cobertura PDF` sem texto).

### 2. O que investigar em cada turma
Faça a análise combinando leitura quantitativa (números exatos do CSV) e leitura qualitativa real de amostras dos textos (curtos, médios, longos e casos atípicos de cada turma). Não avalie apenas por tamanho do texto.

1. **Cobertura e pendências operacionais (listar por turma, atividade e aluno):**
   - Entregas avaliadas com nota e campo `Feedback` vazio (destacar especialmente notas abaixo da máxima sem justificativa).
   - Entregas enviadas sem nota/feedback.
   - Possíveis erros de colagem: texto do próprio estudante colado no campo de feedback, feedback dirigido a outro estudante (nome trocado na saudação), textos duplicados ou quase idênticos entre alunos distintos, feedbacks cortados no meio da frase ou rascunhos/templates antigos deixados no campo.

2. **Legibilidade e estrutura visual:**
   - Uso de múltiplos parágrafos (quebra de linha / linha em branco separando ideias) versus blocos únicos densos ("paredões de texto").
   - Tamanho mediano do maior bloco contínuo sem quebra de parágrafo e extensão média das frases.

3. **Personalização e autenticidade:**
   - Chamamento do estudante pelo nome e referência concreta ao caso, experiência ou texto enviado.
   - Sinais de cópia literal de descritores da rubrica do Moodle ou uso repetitivo de templates entre alunos diferentes.
   - Naturalidade da voz: identificar excesso de elogios genéricos/superlativos artificiais ou vocabulário distante do português brasileiro / cotidiano do SUS (ex.: termos em português europeu).

4. **Qualidade pedagógica e caráter formativo:**
   - Equilíbrio entre reconhecimento específico de pontos fortes e orientações objetivas de aprimoramento / próximos passos.
   - Presença de perguntas abertas ou provocações reflexivas ligadas à prática.
   - Coerência entre nota atribuída e justificativa textual.
   - Evolução ao longo do tempo (comparar atividades iniciais vs. finais ou primeira vs. segunda metade das datas de avaliação).

5. **Estilo autoral de cada facilitador:**
   - Identifique os pontos fortes genuínos e o estilo próprio de escrita de cada turma (mesmo nas turmas que precisam de ajustes).
   - Ao propor orientações ou exemplos de reestruturação, preserve o tom e as características do autor, sem tentar padronizar a voz de todos.

### 3. Regras de conduta na análise
- Baseie toda afirmação em evidências verificáveis do CSV (números exatos e exemplos reais). Nunca invente feedbacks ou alunos.
- Use linguagem clara, direta e respeitosa em português do Brasil, sem chavões ou frases de efeito.
- Se eu anexar mais de um módulo (por exemplo, Módulo 3 e Módulo 4), me diga antes de misturar os resultados e siga o recorte que eu indicar.

### O que eu quero agora:
[Descreva aqui o que você precisa: ex. "liste as pendências urgentes e aponte quais turmas precisam de apoio", "crie orientações individuais preservando o tom de cada facilitador", "selecione 1 bom exemplo de cada turma" etc.]
```

---

## Parte 3 — Uso como Skill em agentes de IA

Para quem usa o repositório em agentes compatíveis com Agent Skills (como Antigravity, Claude Code ou Codex), a skill correspondente já está incluída em:

* `.agents/skills/analisar-feedbacks-desphila/SKILL.md`
* `.agents/skills/analisar-feedbacks-desphila/scripts/inspect_feedbacks.py`

Ela executa a inspeção quantitativa, a checagem de integridade da coleta, a detecção de anomalias operacionais e a extração de amostras reais diretamente no CSV antes de redigir a análise no formato que o usuário pedir.
