import random

# '999999999d6' would hang the server
MAX_DICE = 100
MAX_FACES = 1000

def dice_roller(dice_notation):
    """Roll dice written as 'NdM': N dice with M faces. Wrong input gives no rolls."""

    try:
        parts = dice_notation.split('d')
        if parts[0] == '':
            num_dice = 1
        else:
            num_dice = int(parts[0])

        num_face = int(parts[1])

        if not 1 <= num_dice <= MAX_DICE or not 1 <= num_face <= MAX_FACES:
            return [], 0
        
        rolls = []
        summa = 0

        for _ in range(num_dice):
            roll = random.randint(1, num_face)
            rolls.append(roll)
            summa += roll

        return rolls, summa
        
    except(ValueError, IndexError):
        return [], 0
    