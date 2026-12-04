import bcrypt

DEFAULT_USERNAME = "testuser"
DEFAULT_PASSWORD = "sunshine"
DEFAULT_COST = 10


def make_target(password, cost, username=DEFAULT_USERNAME):
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=cost))
    shadow_line = f"{username}:{hashed.decode()}"
    return shadow_line, hashed


if __name__ == "__main__":
    shadow_line, hashed = make_target(DEFAULT_PASSWORD, DEFAULT_COST)
    print(shadow_line)
    print(bcrypt.checkpw(DEFAULT_PASSWORD.encode(), hashed))
