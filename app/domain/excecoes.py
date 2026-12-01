class EmailJaCadastradoError(ValueError):
    """Indica que o e-mail ja pertence a outro usuario."""


class RecursoNaoEncontradoError(LookupError):
    """Indica que um registro necessario para a operacao nao existe."""


class UsuarioNaoEncontradoError(RecursoNaoEncontradoError):
    """Indica que o usuario informado nao existe."""


class SalaNaoEncontradaError(RecursoNaoEncontradoError):
    """Indica que a sala informada nao existe."""


class ReservaNaoEncontradaError(RecursoNaoEncontradoError):
    """Indica que a reserva informada nao existe."""


class SalaInativaError(ValueError):
    """Indica que a sala existe, mas nao aceita novas reservas."""


class HorarioReservaInvalidoError(ValueError):
    """Indica que o periodo solicitado nao respeita as regras de horario."""


class ConflitoHorarioError(ValueError):
    """Indica que a sala ja possui reserva em periodo sobreposto."""


class TransicaoReservaInvalidaError(ValueError):
    """Indica que o estado atual da reserva nao permite a operacao."""


class ReservaRejeitadaPorPoliticaError(ValueError):
    """Indica que uma politica de reserva recusou a solicitacao."""
