SESSION_MAPPING = {
    'quali': 'Qualifying',
    'qualifying': 'Qualifying',
    'fp1': 'Practice 1',
    'practice 1': 'Practice 1',
    'fp2': 'Practice 2',
    'practice 2': 'Practice 2',
    'fp3': 'Practice 3',
    'practice 3': 'Practice 3',
    'sprint': 'Sprint',
    'sprint qualifying': 'Sprint Qualifying',
    'race': 'Race'
}

f1_driver_numbers_2025 = {
    "Max Verstappen": 1,
    "Lando Norris": 4,
    "Gabriel Bortoleto": 5,
    "Isack Hadjar": 6,
    "Jack Doohan": 7,
    "Pierre Gasly": 10,
    "Andrea Kimi Antonelli": 12,
    "Fernando Alonso": 14,
    "Charles Leclerc": 16,
    "Lance Stroll": 18,
    "Yuki Tsunoda": 22,
    "Alex Albon": 23,
    "Nico Hülkenberg": 27,
    "Liam Lawson": 30,
    "Esteban Ocon": 31,
    "Lewis Hamilton": 44,
    "Carlos Sainz": 55,
    "George Russell": 63,
    "Oscar Piastri": 81,
    "Oliver Bearman": 87
}

# Reverse mapping for number → name
f1_number_to_driver_2025 = {v: k for k, v in f1_driver_numbers_2025.items()}