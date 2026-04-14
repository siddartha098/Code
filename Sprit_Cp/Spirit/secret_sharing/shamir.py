import random

# Polynomial function
def polynomial(x, coeffs, prime):
    result = 0
    for power, coeff in enumerate(coeffs):
        result += coeff * (x ** power)
    return result % prime


# Generate shares
def generate_shares(secret, n, k, prime=208351617316091241234326746312124448251235562226470491514186331217050270460481):
    
    coeffs = [secret] + [random.randrange(1, prime) for _ in range(k-1)]
    
    shares = []
    for i in range(1, n+1):
        y = polynomial(i, coeffs, prime)
        shares.append((i, y))
    
    return shares


# Lagrange Interpolation
def reconstruct_secret(shares, prime):
    
    secret = 0
    
    for j, (xj, yj) in enumerate(shares):
        num = 1
        den = 1
        
        for m, (xm, _) in enumerate(shares):
            if m != j:
                num = (num * (-xm)) % prime
                den = (den * (xj - xm)) % prime
        
        lagrange = num * pow(den, -1, prime)
        secret += yj * lagrange
    
    return secret % prime