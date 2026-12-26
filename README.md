# Análise e Projeto OO — modelo de service desk

Case de modelagem orientada a objetos, reconstruído como código executável
a partir da disciplina de Análise e Projeto Orientado a Objetos
(Unigranrio/Afya, 2026/2 — Roteiro 1 com nota máxima). Não é o documento
original do AVA: é uma reconstrução de estudo, com dados fictícios, para
demonstrar os conceitos de forma verificável.

## O que o modelo demonstra

- **Abstração e herança**: `Pessoa` (classe abstrata) → `Solicitante` e
  `Tecnico`, cada um com seu `papel()` (polimorfismo).
- **Encapsulamento**: o status do `Chamado` só muda por métodos que
  validam a transição; comentários são expostos como tupla imutável;
  a carga do técnico só muda por `registrar_atribuicao/conclusao`.
- **Máquina de estados**: aberto → em atendimento ⇄ aguardando
  solicitante → resolvido → fechado, com reabertura de resolvido e
  exceção `TransicaoInvalida` para o resto.
- **Composição**: `FilaDeAtendimento` agrega chamados, ordena pendentes
  por prioridade/idade e despacha para o técnico menos carregado.
- **Regra de negócio**: SLA por prioridade (crítica 4h … baixa 72h) e
  detecção de chamados estourados.

## Diagrama de classes (Mermaid)

```mermaid
classDiagram
    class Pessoa {
        <<abstract>>
        +nome
        +email
        +papel()*
    }
    class Solicitante {
        +departamento
        +papel()
    }
    class Tecnico {
        +especialidade
        +chamados_ativos
        +registrar_atribuicao()
        +registrar_conclusao()
    }
    class Chamado {
        +titulo
        +prioridade
        +status
        +prazo_sla
        +atribuir(tecnico)
        +comentar(autor, texto)
        +resolver()
        +fechar()
    }
    class Comentario {
        +autor
        +texto
        +criado_em
    }
    class FilaDeAtendimento {
        +adicionar(chamado)
        +pendentes()
        +despachar(tecnicos)
        +estourados()
    }
    Pessoa <|-- Solicitante
    Pessoa <|-- Tecnico
    Chamado --> Solicitante : aberto por
    Chamado --> Tecnico : atribuido a
    Chamado *-- Comentario : contem
    FilaDeAtendimento o-- Chamado : agrega
```

## Como rodar

```bash
python3 -m unittest -v
```

6 testes: fluxo feliz, transição inválida, polimorfismo, SLA,
imutabilidade externa dos comentários e despacho balanceado.

## Decisões e limites

- Python (biblioteca padrão) em vez do Java do roteiro original, para o
  case rodar em qualquer máquina sem setup; os conceitos são os mesmos.
- Sem persistência nem interface: o foco é o modelo de domínio.
- Próximo passo natural: persistir em SQLite e expor via API, como no
  case de e-commerce de Programação Web.
