# Decisão 0001 — Ativar a fase 2

- **Data:** 04/12/2026
- **Decisor:** Presidente (Vitor)
- **Status:** aprovada e aplicada no repositório

## Decisão
Ativar CTO, Especialista Comercial e Especialista em Marketing. DevOps passa para a fase 3 (primeira venda).

## Contestação registrada (seção 17.11)
O gatilho previsto para a fase 2 era "2 semanas medindo cota + 1 experimento com evidência de interesse".
Nenhum dos dois foi cumprido: a fase 1 ainda não foi instalada no PC e nenhuma oportunidade foi validada.
Riscos: os 3 agentes novos dividem a mesma cota do Claude Pro com o CEO; sem um experimento definido,
Comercial e Marketing não têm o que vender.

## Mitigação adotada
1. Os agentes da fase 2 só recebem trabalho ligado a um experimento aberto em `company/experiments/`.
2. Concorrência continua 1 por provedor; o COO sinaliza se a fila do Claude passar de 5 tarefas.
3. Revisão em 2 semanas após a instalação: se Comercial/Marketing não tiverem produzido um ativo aprovado,
   voltam a pausar.

## Consequência prática
A ordem de trabalho da fase 2 está em `company/experiments/PLAYBOOK-FASE-2.md`.
