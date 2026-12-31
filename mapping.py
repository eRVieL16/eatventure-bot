"""
Mapping city -> urutan restoran (stage) Eatventure.

Sumber: wiki komunitas (eatventure-games.fandom.com, diambil 2026-12-16) dan daftar urutan
city WriterParty. Setelah city 60 (Santiago), urutan kembali ke San Francisco (city 61), dst.
Koreksi: Helsinki & Gothenburg stage 3 ditulis "Ice Cream Stand" di wiki; diganti
"Ice Cream Truck" (stage 3 selalu truck). Verifikasi di game sebelum dipercaya penuh.
"""

CITIES_PER_LOOP = 60

# kind: 1 small stand (max 25), 2 big stand (50), 3 truck (75),
#       4 small restaurant (150), 5 big restaurant (250)
KIND_MAX_LEVEL = {1: 25, 2: 50, 3: 75, 4: 150, 5: 250}

RESTAURANTS = {
    "Lemonade Stand": (1, ["Lemonade"]),
    "Hot Dog Stand": (1, ["Hot Dog"]),
    "Ice Cream Stand": (1, ["Ice Cream"]),
    "Street Nuts": (1, ["Nuts"]),
    "Dango Stand": (1, ["Dango"]),
    "Food Stand": (2, ["Soda", "Hot Dog"]),
    "News Stand": (2, ["Newspaper", "Moon Bar"]),
    "Taco Stand": (2, ["Tacos", "Wrap"]),
    "Floral Stand": (2, ["Rose", "Cactus"]),
    "Big Ice Cream Stand": (2, ["Ice Cream", "Popsicle"]),
    "Waffle Stand": (2, ["Waffles", "Donut"]),
    "Curry Wurst Stand": (2, ["Soda", "Curry Wurst"]),
    "Food Truck": (3, ["Fries", "Wrap", "Milk Shake"]),
    "Coffee Truck": (3, ["Coffee", "Croissant", "Sandwich"]),
    "Ice Cream Truck": (3, ["Ice Cream", "Popsicle", "Moon Bar"]),
    "Ramen Truck": (3, ["Ramen", "Kare-Raisu", "Green Tea"]),
    "Cafe": (4, ["Coffee", "Muffins", "Cheese Cake", "Sandwich"]),
    "Fast Food": (4, ["Soda", "Fries", "Burger", "Nuggets", "Pizza"]),
    "Drive Thru": (4, ["Donut", "Coffee", "Cookies", "Croissant", "Muffins", "Ice Cream", "Milk Shake"]),
    "Pizzeria": (4, ["Pizza", "Soda", "Garlic Bread", "Calzone"]),
    "Coffee House": (4, ["Turkish Coffee", "Mocktail", "Nuts", "Sandwich", "Baklava", "Knaef"]),
    "Mocktail Bar": (4, ["Mocktail", "Grape Juice", "Nuts", "Sandwich"]),
    "Joghurt House": (4, ["Frozen Joghurt", "Popsicle", "Ice Cream", "Milkshake"]),
    "Tapas Bar": (4, ["Apple Juice", "Sandwich", "Olives", "Shrimps"]),
    "Sushi Bar": (4, ["Sushi", "Sashimi", "Green Tea", "Mochi", "Kare-Raisu"]),
    "Cheese Shop": (4, ["Cheese", "Mozzarella", "Baguette", "Feta", "Cottage Cheese", "Blue Cheese"]),
    "Fish and Chips Shop": (4, ["Fish n'Chips", "Fries", "Soda", "Burger", "Sausages"]),
    "Cafe Napolita": (4, ["Coffee", "Moon Bar", "Muffins", "Baguette"]),
    "Dessert Co": (4, ["Milk Shake", "Waffles", "Pancakes", "Sweet Balls", "Tiramisu"]),
    "Baklava Shop": (4, ["Baklava", "Turkish Delight", "Sweet Balls", "Knaef"]),
    "Kebab Shop": (4, ["Doner Kebab", "Burger", "Soda", "Wrap", "Turkish Coffee"]),
    "Lobster House": (4, ["Grape Juice", "Salad", "Tomato Soup", "Fish n'Chips", "Oyster", "Lobster"]),
    "Dumpling Hut": (4, ["Dumplings", "Tomato Soup", "Dango", "Sweet Balls"]),
    "Burrito King": (4, ["Soda", "Tacos", "Wrap", "Milk Shake"]),
    "Restaurant": (5, ["Grape Juice", "Salad", "Tomato Soup", "Spaghetti", "Special Burger", "Fish", "Cheese Cake", "Turkey", "Steak", "Lobster"]),
    "Diner": (5, ["Coffee", "Soda", "Egg", "Fries", "Onion Rings", "Burger", "Pizza", "Ice Cream", "Pancakes", "Waffles"]),
    "Big Drive Thru": (5, ["Soda", "Fries", "Onion Rings", "Burger", "Nuggets", "Chicken Bucket", "Milk Shake", "Pizza", "Hot Dog", "Special Burger"]),
    "Seafood Restaurant": (5, ["Grape Juice", "Salad", "Tomato Soup", "Garlic Bread", "Fish n'Chips", "Shrimps", "Fish", "Sweet Balls", "Lobster", "Oyster"]),
    "Italiano": (5, ["Salad", "Tomato Soup", "Grape Juice", "Mozzarella", "Spaghetti", "Calzone", "Pizza", "Lasagne", "Ravioli", "Tiramisu"]),
    "Mezze Bar": (5, ["Doner Kebab", "Turkish Coffee", "Mocktail", "Salad", "Hummus", "Falafel", "Shish Taouk", "Steak", "Baklava", "Knaef"]),
    "Apple Juice Bar": (5, ["Apple Juice", "Mocktail", "Grape Juice", "Nuts", "Fries", "Garlic Bread", "Curry Wurst", "Pizza", "Burger", "Steak"]),
    "The Fresh Kitchen": (5, ["Grape Juice", "Apple Juice", "Tomato Soup", "Lasagne", "Spaghetti", "Ravioli", "Ramen", "Shish Taouk", "Fish", "Oyster"]),
    "Drive Thru Take Out": (5, ["Soda", "Fries", "Onion Rings", "Nuggets", "Hot Dog", "Chicken Bucket", "Burger", "Doner Kebab", "Fish n'Chips", "Pizza"]),
}

# Urutan 60 city dalam satu putaran; tiap city: urutan restoran (stage 1..n)
CITY_ORDER = [
    ("San Francisco", ["Lemonade Stand", "Food Stand", "Food Truck", "Cafe", "Fast Food", "Drive Thru", "Restaurant"]),
    ("New York", ["Hot Dog Stand", "News Stand", "Coffee Truck", "Pizzeria", "Coffee House", "Diner"]),
    ("Miami", ["Ice Cream Stand", "Taco Stand", "Ice Cream Truck", "Mocktail Bar", "Joghurt House", "Tapas Bar", "Big Drive Thru"]),
    ("Paris", ["Ice Cream Stand", "Food Stand", "Coffee Truck", "Cafe", "Sushi Bar", "Drive Thru", "Seafood Restaurant"]),
    ("London", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Cheese Shop", "Pizzeria", "Fish and Chips Shop", "Big Drive Thru"]),
    ("Tokyo", ["Dango Stand", "Big Ice Cream Stand", "Ramen Truck", "Fast Food", "Sushi Bar", "Mocktail Bar", "Restaurant"]),
    ("Venice", ["Ice Cream Stand", "Waffle Stand", "Coffee Truck", "Cafe Napolita", "Pizzeria", "Dessert Co", "Italiano"]),
    ("Beirut", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Baklava Shop", "Kebab Shop", "Coffee House", "Mezze Bar"]),
    ("Berlin", ["Ice Cream Stand", "Curry Wurst Stand", "Food Truck", "Cafe", "Kebab Shop", "Sushi Bar", "Apple Juice Bar"]),
    ("Oslo", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Cheese Shop", "Lobster House", "Fish and Chips Shop", "Restaurant"]),
    ("Rome", ["Ice Cream Stand", "Waffle Stand", "Coffee Truck", "Dessert Co", "Pizzeria", "Cafe Napolita", "Italiano"]),
    ("Warsaw", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Cheese Shop", "Dumpling Hut", "Cafe", "The Fresh Kitchen"]),
    ("Johannesburg", ["Dango Stand", "Floral Stand", "Ice Cream Truck", "Fast Food", "Mocktail Bar", "Burrito King", "Drive Thru Take Out"]),
    ("Stockholm", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Coffee House", "Lobster House", "Joghurt House", "The Fresh Kitchen"]),
    ("Mexico City", ["Ice Cream Stand", "Taco Stand", "Food Truck", "Tapas Bar", "Burrito King", "Mocktail Bar", "Drive Thru Take Out"]),
    ("Portland", ["Hot Dog Stand", "Food Stand", "Ramen Truck", "Cafe", "Joghurt House", "Lobster House", "Diner"]),
    ("Toronto", ["Ice Cream Stand", "News Stand", "Food Truck", "Fast Food", "Mocktail Bar", "Drive Thru Take Out"]),
    ("Sydney", ["Lemonade Stand", "Big Ice Cream Stand", "Ice Cream Truck", "Fish and Chips Shop", "Kebab Shop", "Cafe Napolita", "Seafood Restaurant"]),
    ("Lyon", ["Street Nuts", "Waffle Stand", "Coffee Truck", "Dessert Co", "Cheese Shop", "Drive Thru", "The Fresh Kitchen"]),
    ("Glasgow", ["Lemonade Stand", "Floral Stand", "Food Truck", "Dumpling Hut", "Fish and Chips Shop", "Burrito King", "Big Drive Thru"]),
    ("Beijing", ["Dango Stand", "News Stand", "Ramen Truck", "Pizzeria", "Sushi Bar", "Dumpling Hut", "Restaurant"]),
    ("Bruges", ["Lemonade Stand", "Big Ice Cream Stand", "Coffee Truck", "Cafe Napolita", "Baklava Shop", "Tapas Bar", "Italiano"]),
    ("Istanbul", ["Ice Cream Stand", "Floral Stand", "Ice Cream Truck", "Kebab Shop", "Coffee House", "Baklava Shop", "Mezze Bar"]),
    ("Hamburg", ["Street Nuts", "Curry Wurst Stand", "Food Truck", "Cafe", "Kebab Shop", "Sushi Bar", "Apple Juice Bar"]),
    ("Zurich", ["Hot Dog Stand", "Curry Wurst Stand", "Ramen Truck", "Cheese Shop", "Lobster House", "Fish and Chips Shop", "Restaurant"]),
    ("Milan", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Dessert Co", "Pizzeria", "Cafe Napolita", "Italiano"]),
    ("Budapest", ["Dango Stand", "Waffle Stand", "Coffee Truck", "Fast Food", "Coffee House", "Drive Thru", "Mezze Bar"]),
    ("Nairobi", ["Dango Stand", "Food Stand", "Food Truck", "Joghurt House", "Tapas Bar", "Mocktail Bar", "Big Drive Thru"]),
    ("Helsinki", ["Hot Dog Stand", "News Stand", "Ice Cream Truck", "Cafe", "Cheese Shop", "Dessert Co", "The Fresh Kitchen"]),
    ("Sao Paulo", ["Ice Cream Stand", "Taco Stand", "Food Truck", "Tapas Bar", "Burrito King", "Mocktail Bar", "Drive Thru Take Out"]),
    ("Seattle", ["Lemonade Stand", "Food Stand", "Food Truck", "Cafe", "Fast Food", "Drive Thru", "Restaurant"]),
    ("San Diego", ["Hot Dog Stand", "News Stand", "Coffee Truck", "Pizzeria", "Coffee House", "Diner"]),
    ("Santa Monica", ["Ice Cream Stand", "Taco Stand", "Ice Cream Truck", "Mocktail Bar", "Joghurt House", "Tapas Bar", "Big Drive Thru"]),
    ("Brussels", ["Ice Cream Stand", "Food Stand", "Coffee Truck", "Cafe", "Sushi Bar", "Drive Thru", "Seafood Restaurant"]),
    ("Luxembourg", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Cheese Shop", "Pizzeria", "Fish and Chips Shop", "Big Drive Thru"]),
    ("Hong Kong", ["Dango Stand", "Big Ice Cream Stand", "Ramen Truck", "Fast Food", "Sushi Bar", "Mocktail Bar", "Restaurant"]),
    ("Treviso", ["Ice Cream Stand", "Waffle Stand", "Coffee Truck", "Cafe Napolita", "Pizzeria", "Dessert Co", "Italiano"]),
    ("Marrakech", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Baklava Shop", "Kebab Shop", "Coffee House", "Mezze Bar"]),
    ("Cologne", ["Ice Cream Stand", "Curry Wurst Stand", "Food Truck", "Cafe", "Kebab Shop", "Sushi Bar", "Apple Juice Bar"]),
    ("Tallinn", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Cheese Shop", "Lobster House", "Fish and Chips Shop", "Restaurant"]),
    ("Florence", ["Ice Cream Stand", "Waffle Stand", "Coffee Truck", "Dessert Co", "Pizzeria", "Cafe Napolita", "Italiano"]),
    ("Prague", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Cheese Shop", "Dumpling Hut", "Cafe", "The Fresh Kitchen"]),
    ("Cape Town", ["Dango Stand", "Floral Stand", "Ice Cream Truck", "Fast Food", "Mocktail Bar", "Burrito King", "Drive Thru Take Out"]),
    ("Copenhagen", ["Street Nuts", "Curry Wurst Stand", "Coffee Truck", "Coffee House", "Lobster House", "Joghurt House", "The Fresh Kitchen"]),
    ("Lima", ["Ice Cream Stand", "Taco Stand", "Food Truck", "Tapas Bar", "Burrito King", "Mocktail Bar", "Drive Thru Take Out"]),
    ("Los Angeles", ["Hot Dog Stand", "Food Stand", "Ramen Truck", "Cafe", "Joghurt House", "Lobster House", "Diner"]),
    ("Pittsburgh", ["Ice Cream Stand", "News Stand", "Food Truck", "Fast Food", "Mocktail Bar", "Drive Thru Take Out"]),
    ("Nassau", ["Lemonade Stand", "Big Ice Cream Stand", "Ice Cream Truck", "Fish and Chips Shop", "Kebab Shop", "Cafe Napolita", "Seafood Restaurant"]),
    ("Madrid", ["Street Nuts", "Waffle Stand", "Coffee Truck", "Dessert Co", "Cheese Shop", "Drive Thru", "The Fresh Kitchen"]),
    ("Amsterdam", ["Lemonade Stand", "Floral Stand", "Food Truck", "Dumpling Hut", "Fish and Chips Shop", "Burrito King", "Big Drive Thru"]),
    ("Seoul", ["Dango Stand", "News Stand", "Ramen Truck", "Pizzeria", "Sushi Bar", "Dumpling Hut", "Restaurant"]),
    ("Birmingham", ["Lemonade Stand", "Big Ice Cream Stand", "Coffee Truck", "Cafe Napolita", "Baklava Shop", "Tapas Bar", "Italiano"]),
    ("Cairo", ["Ice Cream Stand", "Floral Stand", "Ice Cream Truck", "Kebab Shop", "Coffee House", "Baklava Shop", "Mezze Bar"]),
    ("Frankfurt", ["Street Nuts", "Curry Wurst Stand", "Food Truck", "Cafe", "Kebab Shop", "Sushi Bar", "Apple Juice Bar"]),
    ("Quebec", ["Hot Dog Stand", "Curry Wurst Stand", "Ramen Truck", "Cheese Shop", "Lobster House", "Fish and Chips Shop", "Restaurant"]),
    ("Naples", ["Street Nuts", "Floral Stand", "Ice Cream Truck", "Dessert Co", "Pizzeria", "Cafe Napolita", "Italiano"]),
    ("Zagreb", ["Dango Stand", "Waffle Stand", "Coffee Truck", "Fast Food", "Coffee House", "Drive Thru", "Mezze Bar"]),
    ("Pretoria", ["Dango Stand", "Food Stand", "Food Truck", "Joghurt House", "Tapas Bar", "Mocktail Bar", "Big Drive Thru"]),
    ("Gothenburg", ["Hot Dog Stand", "News Stand", "Ice Cream Truck", "Cafe", "Cheese Shop", "Dessert Co", "The Fresh Kitchen"]),
    ("Santiago", ["Ice Cream Stand", "Taco Stand", "Food Truck", "Tapas Bar", "Burrito King", "Mocktail Bar", "Drive Thru Take Out"]),
]


def city_for(city_no):
    """city_no mulai dari 1 dan terus naik lintas putaran (61 = San Francisco lagi)."""
    if city_no < 1:
        raise ValueError(f"city_no harus >= 1, dapat {city_no}")
    return CITY_ORDER[(city_no - 1) % CITIES_PER_LOOP]


def stage_count(city_no):
    return len(city_for(city_no)[1])


def restaurant_for(city_no, stage_idx):
    """stage_idx mulai dari 0."""
    name, stages = city_for(city_no)
    if not 0 <= stage_idx < len(stages):
        raise ValueError(f"{name} hanya punya {len(stages)} stage, dapat stage_idx={stage_idx}")
    return stages[stage_idx]


def restaurant_info(name):
    """(kind, max_level, foods) untuk satu restoran."""
    kind, foods = RESTAURANTS[name]
    return kind, KIND_MAX_LEVEL[kind], foods


# Restoran terakhir tiap city (stage 7, sebelum Fly), ditambah Lobster House (stage 5). Diukur dari profiles/maps (31 Des 2026).
# Makanan di bar yang hanya dilayani pelayan: chef tidak ikut membuatnya, jadi dikerjakan belakangan.
WAITER_FOODS = {
    "Restaurant": ("Grape Juice",),
    "The Fresh Kitchen": ("Grape Juice", "Apple Juice"),
    "Apple Juice Bar": ("Apple Juice", "Mocktail"),
    "Diner": ("Coffee", "Soda"),
    "Lobster House": ("Grape Juice",),
}

# Area pelayan dan tamu di peta (x0, y0, x1, y1). Peti di sini dibuka; peti di dapur berisi chef.
SERVING_AREAS = {
    "Restaurant": ((0, 0, 342, 970), (0, 970, 125, 1200)),
    "The Fresh Kitchen": ((0, 0, 342, 1250),),
    "Apple Juice Bar": ((0, 0, 342, 1330),),
    "Diner": ((0, 0, 342, 1165),),
    "Lobster House": ((0, 0, 342, 1195),),
    "Seafood Restaurant": ((0, 0, 342, 1385),),
    "Italiano": ((0, 0, 342, 1230),),
    "Drive Thru Take Out": ((0, 0, 185, 970),),
    "Big Drive Thru": ((0, 0, 342, 1000),),
    "Mezze Bar": ((165, 0, 342, 1310),),
}


def in_serving_area(restaurant, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in SERVING_AREAS.get(restaurant, ()))


def find_city(name):
    """Nomor city (1..60) dari nama, tanpa peduli huruf besar/kecil."""
    for i, (city, _) in enumerate(CITY_ORDER):
        if city.lower() == name.strip().lower():
            return i + 1
    raise ValueError(f"City tidak dikenal: {name}")


def describe(city_no, stage_idx):
    city, stages = city_for(city_no)
    rest = stages[stage_idx]
    kind, max_level, foods = restaurant_info(rest)
    return (f"{city} (city {city_no}) stage {stage_idx + 1}/{len(stages)}: {rest} "
            f"[{len(foods)} station, max lvl {max_level}]")
