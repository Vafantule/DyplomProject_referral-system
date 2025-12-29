import random
import string


def generate_invite_code() -> str:
    """
    Генерирование 6-символьного пригласительного кода.
    """
    alphabet: str = string.ascii_letters + string.digits
    return "".join(random.choice(alphabet) for _ in range(6))
