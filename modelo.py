"""Modelo orientado a objetos de um service desk (reconstrução de estudo).

Demonstra os conceitos da disciplina de Análise e Projeto Orientado a
Objetos: encapsulamento, herança, polimorfismo, abstração (ABC),
composição e máquina de estados com transições validadas.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


class Prioridade(Enum):
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"

    @property
    def sla_horas(self) -> int:
        return {"baixa": 72, "media": 48, "alta": 24, "critica": 4}[self.value]


class Status(Enum):
    ABERTO = "aberto"
    EM_ATENDIMENTO = "em_atendimento"
    AGUARDANDO_SOLICITANTE = "aguardando_solicitante"
    RESOLVIDO = "resolvido"
    FECHADO = "fechado"


TRANSICOES = {
    Status.ABERTO: {Status.EM_ATENDIMENTO, Status.FECHADO},
    Status.EM_ATENDIMENTO: {
        Status.AGUARDANDO_SOLICITANTE, Status.RESOLVIDO, Status.FECHADO},
    Status.AGUARDANDO_SOLICITANTE: {Status.EM_ATENDIMENTO, Status.FECHADO},
    Status.RESOLVIDO: {Status.FECHADO, Status.EM_ATENDIMENTO},  # reabertura
    Status.FECHADO: set(),
}


class TransicaoInvalida(Exception):
    pass


@dataclass
class Pessoa(ABC):
    nome: str
    email: str

    @abstractmethod
    def papel(self) -> str:
        ...


@dataclass
class Solicitante(Pessoa):
    departamento: str = ""

    def papel(self) -> str:
        return "solicitante"


@dataclass
class Tecnico(Pessoa):
    especialidade: str = "geral"
    _chamados_ativos: int = field(default=0, repr=False)

    def papel(self) -> str:
        return "tecnico"

    @property
    def chamados_ativos(self) -> int:
        return self._chamados_ativos

    def registrar_atribuicao(self) -> None:
        self._chamados_ativos += 1

    def registrar_conclusao(self) -> None:
        if self._chamados_ativos > 0:
            self._chamados_ativos -= 1


@dataclass(frozen=True)
class Comentario:
    autor: Pessoa
    texto: str
    criado_em: datetime


class Chamado:
    """Entidade central. Estado só muda por métodos validados."""

    _contador = 0

    def __init__(self, titulo: str, descricao: str, solicitante: Solicitante,
                 prioridade: Prioridade = Prioridade.MEDIA,
                 criado_em: datetime | None = None):
        if not titulo.strip():
            raise ValueError("titulo nao pode ser vazio")
        Chamado._contador += 1
        self._id = Chamado._contador
        self.titulo = titulo
        self.descricao = descricao
        self.solicitante = solicitante
        self.prioridade = prioridade
        self.criado_em = criado_em or datetime.now()
        self._status = Status.ABERTO
        self._tecnico: Tecnico | None = None
        self._comentarios: list[Comentario] = []

    @property
    def id(self) -> int:
        return self._id

    @property
    def status(self) -> Status:
        return self._status

    @property
    def tecnico(self) -> Tecnico | None:
        return self._tecnico

    @property
    def comentarios(self) -> tuple[Comentario, ...]:
        return tuple(self._comentarios)

    @property
    def prazo_sla(self) -> datetime:
        return self.criado_em + timedelta(hours=self.prioridade.sla_horas)

    def sla_estourado(self, agora: datetime | None = None) -> bool:
        if self._status in (Status.RESOLVIDO, Status.FECHADO):
            return False
        return (agora or datetime.now()) > self.prazo_sla

    def _mudar_status(self, novo: Status) -> None:
        if novo not in TRANSICOES[self._status]:
            raise TransicaoInvalida(
                f"{self._status.value} -> {novo.value} nao permitido")
        self._status = novo

    def atribuir(self, tecnico: Tecnico) -> None:
        if self._status == Status.FECHADO:
            raise TransicaoInvalida("chamado fechado nao recebe tecnico")
        if self._tecnico is not None and self._tecnico is not tecnico:
            self._tecnico.registrar_conclusao()
        if self._tecnico is not tecnico:
            tecnico.registrar_atribuicao()
        self._tecnico = tecnico
        if self._status == Status.ABERTO:
            self._mudar_status(Status.EM_ATENDIMENTO)

    def comentar(self, autor: Pessoa, texto: str) -> Comentario:
        if not texto.strip():
            raise ValueError("comentario vazio")
        c = Comentario(autor, texto, datetime.now())
        self._comentarios.append(c)
        return c

    def aguardar_solicitante(self) -> None:
        self._mudar_status(Status.AGUARDANDO_SOLICITANTE)

    def retomar(self) -> None:
        self._mudar_status(Status.EM_ATENDIMENTO)

    def resolver(self) -> None:
        self._mudar_status(Status.RESOLVIDO)
        if self._tecnico is not None:
            self._tecnico.registrar_conclusao()

    def fechar(self) -> None:
        self._mudar_status(Status.FECHADO)


class FilaDeAtendimento:
    """Composição: a fila agrega chamados e aplica regra de despacho."""

    def __init__(self) -> None:
        self._chamados: list[Chamado] = []

    def adicionar(self, chamado: Chamado) -> None:
        self._chamados.append(chamado)

    def pendentes(self) -> list[Chamado]:
        ordem = {Prioridade.CRITICA: 0, Prioridade.ALTA: 1,
                 Prioridade.MEDIA: 2, Prioridade.BAIXA: 3}
        abertos = [c for c in self._chamados if c.status == Status.ABERTO]
        return sorted(abertos, key=lambda c: (ordem[c.prioridade], c.criado_em))

    def despachar(self, tecnicos: list[Tecnico]) -> int:
        """Atribui cada pendente ao técnico menos carregado."""
        if not tecnicos:
            return 0
        atribuidos = 0
        for chamado in self.pendentes():
            escolhido = min(tecnicos, key=lambda t: t.chamados_ativos)
            chamado.atribuir(escolhido)
            atribuidos += 1
        return atribuidos

    def estourados(self, agora: datetime | None = None) -> list[Chamado]:
        return [c for c in self._chamados if c.sla_estourado(agora)]
