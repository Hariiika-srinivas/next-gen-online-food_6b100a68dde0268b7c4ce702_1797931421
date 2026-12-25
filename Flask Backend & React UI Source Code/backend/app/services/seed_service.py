import os
from decimal import Decimal

from flask import current_app, has_app_context

from app.models import (
    Delivery,
    DeliveryStatus,
    MenuItem,
    Order,
    OrderItem,
    OrderStatus,
    Restaurant,
    User,
    UserRole,
)
from app.models.user import utcnow_iso
from app.repositories import (
    DeliveryRepository,
    OrderRepository,
    RestaurantRepository,
    UserRepository,
)


RESTAURANT_SEED_DATA = [
    # ── Indian Restaurants (10) — unique cover images ────────────────────────
    {
        "key": "punjab_dhaba",
        "owner_email": "restaurant@demo.local",
        "name": "Punjab Dhaba",
        "cuisine": "North Indian",
        "cuisine_origin": "INDIAN",
        "region": "North Indian",
        "country_or_state": "Punjab",
        "description": "Slow-simmered black dals, tandoor breads, and rich Amritsari curries cooked in brass handis.",
        "address": "18 Banjara Hills, Road No. 12, Hyderabad",
        "phone": "+91 40 2335 1101",
        "image_url": "dish_butter_chicken",
        "rating": 4.8,
        "delivery_time_mins": 28,
    },
    {
        "key": "delhi_darbar",
        "owner_email": "delhi@demo.local",
        "name": "Delhi Darbar",
        "cuisine": "North Indian",
        "cuisine_origin": "INDIAN",
        "region": "North Indian",
        "country_or_state": "Delhi",
        "description": "Mughlai gravies, velvety paneer curries, homestyle rajma chawal, and thick mango lassi.",
        "address": "42 Connaught Arcade, Jubilee Hills, Hyderabad",
        "phone": "+91 40 2335 1102",
        "image_url": "dish_paneer_tikka",
        "rating": 4.7,
        "delivery_time_mins": 26,
    },
    {
        "key": "bangalore_darshini",
        "owner_email": "bangalore@demo.local",
        "name": "Bangalore Darshini",
        "cuisine": "South Indian",
        "cuisine_origin": "INDIAN",
        "region": "South Indian",
        "country_or_state": "Karnataka",
        "description": "Crisp fermented dosas, fluffy idlis, golden medu vadas, and roasted coconut chutney.",
        "address": "11 Indiranagar Lane, Madhapur, Hyderabad",
        "phone": "+91 40 2335 1103",
        "image_url": "dish_masala_dosa",
        "rating": 4.9,
        "delivery_time_mins": 20,
    },
    {
        "key": "udupi_upahar",
        "owner_email": "udupi@demo.local",
        "name": "Udupi Upahar",
        "cuisine": "South Indian",
        "cuisine_origin": "INDIAN",
        "region": "South Indian",
        "country_or_state": "Karnataka",
        "description": "Classic Udupi comfort bowls, brass-cup filter coffee, and ghee-rich Mysore sweets.",
        "address": "9 Temple Street, Kondapur, Hyderabad",
        "phone": "+91 40 2335 1104",
        "image_url": "/images/dishes/bisi-bele-bath.jpg",
        "rating": 4.6,
        "delivery_time_mins": 24,
    },
    {
        "key": "hyderabad_biryani",
        "owner_email": "hyderabad@demo.local",
        "name": "Hyderabad Biryani House",
        "cuisine": "South Indian",
        "cuisine_origin": "INDIAN",
        "region": "South Indian",
        "country_or_state": "Telangana",
        "description": "Kacchi dum biryani sealed in dough with aged saffron basmati, fried onions, and mirchi salan.",
        "address": "66 Charminar Plaza, Begumpet, Hyderabad",
        "phone": "+91 40 2335 1105",
        "image_url": "dish_hyderabadi_biryani",
        "rating": 4.9,
        "delivery_time_mins": 32,
    },
    {
        "key": "chennai_tiffin",
        "owner_email": "chennai@demo.local",
        "name": "Chennai Tiffin Centre",
        "cuisine": "South Indian",
        "cuisine_origin": "INDIAN",
        "region": "South Indian",
        "country_or_state": "Tamil Nadu",
        "description": "Ghee roast paper dosas, pepper-spiced Kanchipuram idlis, and aromatic rasam vada.",
        "address": "25 Marina Court, Gachibowli, Hyderabad",
        "phone": "+91 40 2335 1106",
        "image_url": "/images/dishes/ghee-roast-dosa.jpg",
        "rating": 4.7,
        "delivery_time_mins": 22,
    },
    {
        "key": "kerala_spice",
        "owner_email": "kerala@demo.local",
        "name": "Kerala Spice Garden",
        "cuisine": "South Indian",
        "cuisine_origin": "INDIAN",
        "region": "South Indian",
        "country_or_state": "Kerala",
        "description": "Lacy appams with coconut stew, flaky Malabar parottas, and coastal fish curries.",
        "address": "71 Malabar Road, Financial District, Hyderabad",
        "phone": "+91 40 2335 1107",
        "image_url": "/images/dishes/goan-fish-curry.jpg",
        "rating": 4.7,
        "delivery_time_mins": 30,
    },
    {
        "key": "kolkata_kitchen",
        "owner_email": "kolkata@demo.local",
        "name": "Kolkata Kitchen",
        "cuisine": "East Indian",
        "cuisine_origin": "INDIAN",
        "region": "East Indian",
        "country_or_state": "West Bengal",
        "description": "Fragrant Kolkata biryani, mustard fish curries, puffy luchis, and classic chhena sweets.",
        "address": "33 Park Street Annex, Film Nagar, Hyderabad",
        "phone": "+91 40 2335 1108",
        "image_url": "dish_kolkata_biryani",
        "rating": 4.8,
        "delivery_time_mins": 34,
    },
    {
        "key": "mumbai_street",
        "owner_email": "mumbai@demo.local",
        "name": "Mumbai Street Eats",
        "cuisine": "West Indian",
        "cuisine_origin": "INDIAN",
        "region": "West Indian",
        "country_or_state": "Maharashtra",
        "description": "Buttery pav bhaji, crisp vada pav, spicy misal, Kutchi dabeli, and cutting masala chai.",
        "address": "14 Marine Walk, Hitech City, Hyderabad",
        "phone": "+91 40 2335 1109",
        "image_url": "dish_pav_bhaji",
        "rating": 4.8,
        "delivery_time_mins": 21,
    },
    {
        "key": "gujarat_thali",
        "owner_email": "gujarat@demo.local",
        "name": "Gujarat Thali House",
        "cuisine": "West Indian",
        "cuisine_origin": "INDIAN",
        "region": "West Indian",
        "country_or_state": "Gujarat",
        "description": "Wholesome vegetarian thalis, spongy khaman dhokla, dal baati churma, and warm puran poli.",
        "address": "58 Sabarmati Square, Somajiguda, Hyderabad",
        "phone": "+91 40 2335 1110",
        "image_url": "/images/dishes/gujarati-thali.jpg",
        "rating": 4.7,
        "delivery_time_mins": 27,
    },
    # ── International Restaurants (5) — unique cover images ──────────────────
    {
        "key": "seoul_kitchen",
        "owner_email": "seoul@demo.local",
        "name": "Seoul Kitchen",
        "cuisine": "Korean",
        "cuisine_origin": "INTERNATIONAL",
        "region": "Korean",
        "country_or_state": "South Korea",
        "description": "Double-fried gochujang chicken, chewy tteokbokki, sizzling bibimbap, and kimchi rice.",
        "address": "102 Han River Block, Madhapur, Hyderabad",
        "phone": "+91 40 2335 2201",
        "image_url": "dish_korean_fried_chicken",
        "rating": 4.7,
        "delivery_time_mins": 29,
    },
    {
        "key": "tokyo_bowl",
        "owner_email": "tokyo@demo.local",
        "name": "Tokyo Bowl",
        "cuisine": "Japanese",
        "cuisine_origin": "INTERNATIONAL",
        "region": "Japanese",
        "country_or_state": "Japan",
        "description": "Fresh nigiri and maki platters, slow-simmered tonkotsu ramen, and crispy katsu curry.",
        "address": "104 Gachibowli Financial District, Hyderabad",
        "phone": "+91 40 2335 2202",
        "image_url": "dish_truffle_ramen",
        "rating": 4.6,
        "delivery_time_mins": 32,
    },
    {
        "key": "beijing_wok",
        "owner_email": "beijing@demo.local",
        "name": "Beijing Wok",
        "cuisine": "Chinese",
        "cuisine_origin": "INTERNATIONAL",
        "region": "Chinese",
        "country_or_state": "China",
        "description": "High-flame wok noodles, bold schezwan fried rice, and crispy vegetable manchurian.",
        "address": "89 Lotus Arcade, Kukatpally, Hyderabad",
        "phone": "+91 40 2335 2203",
        "image_url": "/images/dishes/hakka-noodles.jpg",
        "rating": 4.5,
        "delivery_time_mins": 25,
    },
    {
        "key": "little_italy",
        "owner_email": "forno@demo.local",
        "name": "Little Italy",
        "cuisine": "Italian",
        "cuisine_origin": "INTERNATIONAL",
        "region": "Italian",
        "country_or_state": "Italy",
        "description": "Stone-baked Margherita pizza, creamy fettuccine alfredo, and baked vegetable lasagna.",
        "address": "77 Madhapur High Street, Hyderabad",
        "phone": "+91 40 2335 2204",
        "image_url": "dish_margherita_pizza",
        "rating": 4.6,
        "delivery_time_mins": 27,
    },
    {
        "key": "mexican_fiesta",
        "owner_email": "mexican@demo.local",
        "name": "Mexican Fiesta",
        "cuisine": "Mexican",
        "cuisine_origin": "INTERNATIONAL",
        "region": "Mexican",
        "country_or_state": "Mexico",
        "description": "Grilled corn tacos, loaded cilantro-lime burrito bowls, and golden cheese quesadillas.",
        "address": "64 Fiesta Plaza, Jubilee Hills, Hyderabad",
        "phone": "+91 40 2335 2205",
        "image_url": "/images/dishes/street-tacos.jpg",
        "rating": 4.5,
        "delivery_time_mins": 26,
    },
]

# 48 Indian + 16 International = 64 dishes (75.0% / 25.0%)
# Unique 1-to-1 image reference per dish (15 generated JPG photos + 49 unique SVG dish cards)
# Tuple: (rest_key, name, category, cuisine, origin, region, spice, portion, tags, trending, desc, ingredients, price_inr, image_url, is_veg, prep_mins)
MENU_SEED_DATA = [
    # Punjab Dhaba (6)
    ("punjab_dhaba", "Butter Chicken", "Curries", "North Indian", "INDIAN", "North Indian", "Medium", "Serves 2", "signature,popular,curry", True, "Char-grilled chicken simmered in buttery tomato-cashew gravy finished with kasuri methi.", "Tandoori chicken, vine tomatoes, cashews, cream, butter, kasuri methi, ginger-garlic", Decimal("349.00"), "dish_butter_chicken", False, 24),
    ("punjab_dhaba", "Dal Makhani", "Curries", "North Indian", "INDIAN", "North Indian", "Mild", "Serves 2", "signature,popular,comfort", True, "Whole urad lentils slow-cooked overnight with butter, ginger, and fresh cream.", "Whole black urad dal, red kidney beans, white butter, tomato puree, cream, ginger", Decimal("269.00"), "dish_dal_makhani", True, 20),
    ("punjab_dhaba", "Chole Bhature", "Street Food", "North Indian", "INDIAN", "North Indian", "Medium", "2 Bhaturas + Chole", "street food,snacks,popular", True, "Tangy Amritsari chickpea curry served with puffed golden bhature and pickled onion.", "Kabuli chickpeas, wheat-maida dough, anardana, black tea, amchur, pickled shallots", Decimal("189.00"), "/images/dishes/chole-bhature.jpg", True, 18),
    ("punjab_dhaba", "Amritsari Kulcha", "Breads", "North Indian", "INDIAN", "North Indian", "Medium", "2 Stuffed Kulchas", "snacks,breads,traditional", False, "Crisp tandoor-baked flatbread stuffed with spiced potato, herbs, and white butter.", "Refined flour, mashed potato, pomegranate seeds, coriander, ajwain, cultured butter", Decimal("169.00"), "/images/dishes/amritsari-kulcha.jpg", True, 16),
    ("punjab_dhaba", "Aloo Paratha", "Breads", "North Indian", "INDIAN", "North Indian", "Mild", "2 Parathas + Curd", "breakfast,breads,comfort", False, "Griddle-toasted whole wheat flatbreads filled with seasoned potato and served with curd.", "Whole wheat atta, boiled potatoes, green chilli, cumin, fresh curd, mango pickle", Decimal("149.00"), "/images/dishes/aloo-paratha.jpg", True, 15),
    ("punjab_dhaba", "Punjabi Thali", "Thalis", "North Indian", "INDIAN", "North Indian", "Medium", "Complete Meal for 1", "thali,signature,popular", True, "Dal makhani, paneer sabzi, jeera rice, butter naan, raita, papad, and gulab jamun.", "Black dal, paneer curry, basmati jeera rice, tandoor naan, cucumber raita, gulab jamun", Decimal("319.00"), "dish_punjabi_thali", True, 22),

    # Delhi Darbar (5)
    ("delhi_darbar", "Paneer Butter Masala", "Curries", "North Indian", "INDIAN", "North Indian", "Mild", "Serves 2", "signature,popular,curry", True, "Soft cottage cheese cubes in a velvety spiced tomato-butter gravy with cream swirl.", "Fresh malai paneer, ripe tomatoes, cashew paste, unsalted butter, cream, cardamom", Decimal("299.00"), "dish_paneer_tikka", True, 20),
    ("delhi_darbar", "Rajma Chawal", "Rice & Bowls", "North Indian", "INDIAN", "North Indian", "Mild", "Serves 1", "comfort,popular,lunch", False, "Slow-cooked Jammu kidney beans in tomato-ginger masala served over steamed basmati rice.", "Chitra rajma beans, aged basmati rice, onion-tomato masala, ginger, cumin, coriander", Decimal("219.00"), "/images/dishes/rajma-chawal.jpg", True, 18),
    ("delhi_darbar", "Tandoori Roti", "Breads", "North Indian", "INDIAN", "North Indian", "Mild", "Set of 2", "breads,side", False, "Whole wheat flatbread blistered in a clay tandoor and brushed lightly with ghee.", "Stone-ground whole wheat flour, filtered water, sea salt, clarified cow ghee", Decimal("69.00"), "/images/dishes/tandoori-roti.jpg", True, 10),
    ("delhi_darbar", "Butter Naan", "Breads", "North Indian", "INDIAN", "North Indian", "Mild", "Set of 2", "breads,side", False, "Soft leavened flatbread baked on tandoor walls and finished with salted butter.", "Fermented refined flour, yogurt, milk, nigella seeds, salted butter, coriander", Decimal("89.00"), "/images/dishes/butter-naan.jpg", True, 10),
    ("delhi_darbar", "Sweet Mango Lassi", "Beverages", "North Indian", "INDIAN", "North Indian", "Mild", "350 ml Chilled", "beverages,drinks,refreshing", True, "Thick churned curd blended with ripe Alphonso mango pulp and crushed cardamom.", "Set thick yogurt, Alphonso mango pulp, cane sugar, green cardamom, slivered pistachio", Decimal("119.00"), "/images/dishes/sweet-mango-lassi.jpg", True, 6),

    # Bangalore Darshini (5)
    ("bangalore_darshini", "Masala Dosa", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "1 Dosa + Sambar & 2 Chutneys", "signature,popular,breakfast", True, "Golden crisp fermented crepe filled with turmeric potato palya, served with coconut chutney and sambar.", "Fermented rice-urad batter, turmeric potato masala, curry leaves, coconut chutney, sambar", Decimal("139.00"), "dish_masala_dosa", True, 14),
    ("bangalore_darshini", "Mysore Masala Dosa", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Spicy", "1 Dosa + Sambar & Chutney", "signature,popular,spicy", True, "Crisp red-garlic chutney layered dosa stuffed with spiced potato masala and ghee.", "Rice-lentil batter, Byadgi chilli-garlic chutney, spiced potato palya, cow ghee", Decimal("159.00"), "/images/dishes/mysore-masala-dosa.jpg", True, 15),
    ("bangalore_darshini", "Idli Sambar", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "3 Idlis + Sambar & Chutney", "breakfast,healthy,popular", False, "Steamed feather-soft rice cakes paired with drumstick sambar and fresh coconut chutney.", "Parboiled rice, urad dal, toor dal, drumsticks, tamarind, grated coconut, curry leaves", Decimal("99.00"), "dish_idli_sambar", True, 10),
    ("bangalore_darshini", "Medu Vada", "Snacks", "South Indian", "INDIAN", "South Indian", "Mild", "2 Vadas + Sambar & Chutney", "snacks,street food,breakfast", False, "Crisp urad dal fritters spiced with curry leaves, ginger, and black peppercorns.", "Fluffy ground urad dal, crushed black pepper, ginger, green chillies, curry leaves", Decimal("109.00"), "/images/dishes/medu-vada.jpg", True, 12),
    ("bangalore_darshini", "Rava Dosa", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "1 Large Dosa + Chutneys", "breakfast,crispy", False, "Lacy semolina-rice crepe studded with green chilli, cumin, onion, and cashews.", "Roasted sooji, rice flour, cumin seeds, chopped onions, green chillies, cashew pieces", Decimal("149.00"), "/images/dishes/rava-dosa.jpg", True, 16),

    # Udupi Upahar (4)
    ("udupi_upahar", "Bisi Bele Bath", "Rice & Bowls", "South Indian", "INDIAN", "South Indian", "Medium", "Serves 1 + Kara Boondi", "traditional,comfort", False, "Karnataka spiced rice-lentil medley tossed with seasonal vegetables, tamarind, and ghee.", "Sona masoori rice, toor dal, roasted spice blend, shallots, carrot, beans, kara boondi", Decimal("169.00"), "/images/dishes/bisi-bele-bath.jpg", True, 18),
    ("udupi_upahar", "Ven Pongal", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "Serves 1 + Coconut Chutney", "breakfast,comfort", False, "Warm ghee-tempered rice and moong dal scented with cumin, black pepper, and curry leaves.", "Short-grain rice, split yellow moong dal, whole peppercorns, cumin, cashews, ghee", Decimal("129.00"), "/images/dishes/ven-pongal.jpg", True, 14),
    ("udupi_upahar", "Filter Coffee", "Beverages", "South Indian", "INDIAN", "South Indian", "Mild", "200 ml Brass Decoction", "beverages,drinks,popular", False, "Strong Chikmagalur coffee decoction frothed with hot farm milk in traditional davara style.", "Chikmagalur arabica-chicory decoction, full-cream boiled milk, raw cane sugar", Decimal("79.00"), "/images/dishes/filter-coffee.jpg", True, 6),
    ("udupi_upahar", "Mysore Pak", "Desserts", "South Indian", "INDIAN", "South Indian", "Mild", "2 Pieces (120g)", "desserts,sweets,traditional", False, "Melt-in-the-mouth roasted gram flour sweet enriched with pure clarified ghee.", "Fine roasted besan, pure cow ghee, crystal sugar syrup, cardamom essence", Decimal("139.00"), "/images/dishes/mysore-pak.jpg", True, 5),

    # Hyderabad Biryani House (3)
    ("hyderabad_biryani", "Hyderabadi Biryani", "Biryani", "South Indian", "INDIAN", "South Indian", "Spicy", "Serves 1–2 (650g) + Raita", "signature,popular,biryani", True, "Slow dum-cooked saffron basmati layered with spiced chicken, mint, crispy onions, and raita.", "Marinated chicken, aged basmati rice, saffron milk, birista onions, mint, garam masala", Decimal("329.00"), "dish_hyderabadi_biryani", False, 28),
    ("hyderabad_biryani", "Mirchi Ka Salan", "Curries", "South Indian", "INDIAN", "South Indian", "Medium", "250 ml Bowl", "curry,side,traditional", False, "Classic Hyderabadi peanut, sesame, and tamarind gravy simmered with green chillies.", "Bhavnagri green chillies, roasted peanuts, white sesame, dry coconut, tamarind pulp", Decimal("149.00"), "/images/dishes/mirchi-ka-salan.jpg", True, 14),
    ("hyderabad_biryani", "Double Ka Meetha", "Desserts", "South Indian", "INDIAN", "South Indian", "Mild", "Serves 1 (160g)", "desserts,sweets,traditional", False, "Royal bread pudding soaked in saffron-cardamom rabri and garnished with toasted nuts.", "Ghee-toasted milk bread, saffron rabri, green cardamom, rose water, pistachios, almonds", Decimal("129.00"), "/images/dishes/double-ka-meetha.jpg", True, 8),

    # Chennai Tiffin Centre (3)
    ("chennai_tiffin", "Crispy Ghee Roast Dosa", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "1 Giant Cone + 3 Chutneys", "signature,breakfast,crispy", True, "Paper-thin cone dosa roasted in fragrant cow ghee served with tomato, mint, and coconut chutneys.", "Aged fermented batter, fragrant cow ghee, coconut, tomato-onion and mint chutneys", Decimal("159.00"), "/images/dishes/ghee-roast-dosa.jpg", True, 14),
    ("chennai_tiffin", "Kanchipuram Idli", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "2 Spiced Idlis + Chutney", "breakfast,traditional", False, "Traditional temple-style steamed idlis flavoured with crushed pepper, ginger, and cumin.", "Coarse rice-urad batter, crushed black pepper, dried ginger, cumin, cashews, curry leaves", Decimal("119.00"), "/images/dishes/kanchipuram-idli.jpg", True, 12),
    ("chennai_tiffin", "Rasam Vada", "Snacks", "South Indian", "INDIAN", "South Indian", "Medium", "2 Vadas in Hot Rasam", "snacks,comfort", False, "Crispy medu vadas soaked in tangy pepper-tamarind rasam finished with cilantro.", "Urad dal vadas, ripe tomatoes, tamarind extract, garlic, pepper-cumin powder, cilantro", Decimal("129.00"), "/images/dishes/rasam-vada.jpg", True, 12),

    # Kerala Spice Garden (4)
    ("kerala_spice", "Kerala Appam & Stew", "Tiffin & Dosas", "South Indian", "INDIAN", "South Indian", "Mild", "2 Appams + Vegetable Stew", "signature,coastal,comfort", False, "Soft-centered lacy rice hoppers paired with creamy cardamom-coconut vegetable stew.", "Fermented rice-coconut batter, thick coconut milk, potatoes, carrots, peas, whole spices", Decimal("239.00"), "/images/dishes/kerala-appam-stew.jpg", True, 20),
    ("kerala_spice", "Kerala Parotta & Curry", "Breads", "South Indian", "INDIAN", "South Indian", "Medium", "2 Flaky Parottas + Curry", "popular,coastal", False, "Layered Malabar flatbreads served alongside aromatic roasted coconut vegetable kurma.", "Layered flaky maida dough, roasted coconut, fennel, shallots, mixed vegetables, curry leaves", Decimal("229.00"), "/images/dishes/kerala-parotta-curry.jpg", True, 22),
    ("kerala_spice", "Goan Fish Curry", "Curries", "West Indian", "INDIAN", "West Indian", "Spicy", "Serves 1–2 + Steamed Rice", "coastal,curry,signature", True, "Fresh coastal catch simmered in tangy kokum, roasted Kashmiri chilli, and coconut milk gravy.", "Kingfish steaks, fresh coconut milk, Kashmiri red chillies, kokum petals, turmeric, garlic", Decimal("379.00"), "/images/dishes/goan-fish-curry.jpg", False, 25),
    ("kerala_spice", "Tender Coconut Payasam", "Desserts", "South Indian", "INDIAN", "South Indian", "Mild", "220 ml Chilled Bowl", "desserts,sweets,beverages", False, "Silky chilled kheer crafted with tender coconut pulp, cardamom, and jaggery milk.", "Tender coconut flesh, reduced coconut milk, palm jaggery, cardamom, golden raisins", Decimal("149.00"), "/images/dishes/tender-coconut-payasam.jpg", True, 6),

    # Kolkata Kitchen (8)
    ("kolkata_kitchen", "Kolkata Biryani", "Biryani", "East Indian", "INDIAN", "East Indian", "Mild", "Serves 1–2 (650g) + Egg", "signature,popular,biryani", True, "Delicate kewra-scented basmati layered with spiced chicken, soft saffron potato, and boiled egg.", "Basmati rice, chicken, golden spiced potato, boiled egg, kewra water, saffron, mace", Decimal("319.00"), "dish_kolkata_biryani", False, 28),
    ("kolkata_kitchen", "Bengali Fish Curry", "Curries", "East Indian", "INDIAN", "East Indian", "Medium", "Serves 1–2 + Rice", "signature,curry,coastal", True, "Rohu fish steaks braised in pungent yellow mustard, green chilli, and turmeric gravy.", "Fresh rohu steaks, yellow-black mustard paste, cold-pressed mustard oil, green chillies", Decimal("339.00"), "dish_bengali_fish_curry", False, 24),
    ("kolkata_kitchen", "Luchi Aloo Dum", "Snacks", "East Indian", "INDIAN", "East Indian", "Mild", "4 Luchis + Aloo Dum", "breakfast,snacks,traditional", False, "Golden puffed maida breads paired with slow-cooked cumin and Kashmiri chilli baby potatoes.", "Refined flour dough, baby potatoes, hing, roasted cumin, Kashmiri chilli, bay leaf", Decimal("179.00"), "/images/dishes/luchi-aloo-dum.jpg", True, 18),
    ("kolkata_kitchen", "Macher Jhol", "Curries", "East Indian", "INDIAN", "East Indian", "Mild", "Serves 1–2", "curry,traditional,comfort", False, "Homestyle light Bengali fish stew with potato wedges, tomato, kalonji, and fresh coriander.", "Rohu fish fillets, potato wedges, nigella seeds, ripe tomato, turmeric, ginger, coriander", Decimal("309.00"), "/images/dishes/macher-jhol.jpg", False, 22),
    ("kolkata_kitchen", "Dhokar Dalna", "Curries", "East Indian", "INDIAN", "East Indian", "Medium", "Serves 1–2", "curry,traditional", False, "Crisp spiced chana dal cakes gently simmered in a fragrant ginger-cumin tomato gravy.", "Bengal gram lentil cakes, ginger paste, cumin, tomato puree, bay leaf, garam masala", Decimal("249.00"), "/images/dishes/dhokar-dalna.jpg", True, 20),
    ("kolkata_kitchen", "Mishti Doi", "Desserts", "East Indian", "INDIAN", "East Indian", "Mild", "150 g Earthen Pot", "desserts,sweets,popular", True, "Slow-caramelized sweet Bengali yogurt set traditionally inside a breathable clay cup.", "Full-cream reduced milk, date palm jaggery, live yogurt culture, crushed pistachios", Decimal("109.00"), "/images/dishes/mishti-doi.jpg", True, 5),
    ("kolkata_kitchen", "Rasgulla", "Desserts", "East Indian", "INDIAN", "East Indian", "Mild", "3 Pieces in Syrup", "desserts,sweets,traditional", False, "Cloud-soft cottage cheese dumplings steeped in light fragrant cardamom sugar syrup.", "Fresh hand-kneaded chhena, light cane sugar syrup, green cardamom pods, saffron strands", Decimal("99.00"), "/images/dishes/rasgulla.jpg", True, 5),
    ("kolkata_kitchen", "Chhena Poda", "Desserts", "East Indian", "INDIAN", "East Indian", "Mild", "2 Baked Slices", "desserts,sweets,traditional", False, "Caramelized Odisha-style baked cottage cheese cake dotted with cashews and raisins.", "Fresh chhena, caramelized sugar, semolina, roasted cashews, raisins, cardamom ghee", Decimal("149.00"), "/images/dishes/chhena-poda.jpg", True, 5),

    # Mumbai Street Eats (6)
    ("mumbai_street", "Pav Bhaji", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "Bhaji + 2 Buttered Pav", "street food,snacks,popular", True, "Slow-mashed spiced vegetable bhaji topped with white butter, lime, onion, and toasted pav.", "Potatoes, cauliflower, green peas, tomatoes, pav bhaji masala, butter, toasted ladi pav", Decimal("169.00"), "dish_pav_bhaji", True, 16),
    ("mumbai_street", "Vada Pav", "Street Food", "West Indian", "INDIAN", "West Indian", "Spicy", "2 Pieces + Fried Chillies", "street food,snacks,popular", True, "Crispy spiced potato fritter tucked inside soft ladi pav with fiery dry garlic chutney.", "Spiced potato batata vada, gram flour batter, ladi pav, red garlic chutney, green chillies", Decimal("89.00"), "dish_vada_pav", True, 10),
    ("mumbai_street", "Misal Pav", "Street Food", "West Indian", "INDIAN", "West Indian", "Spicy", "Misal + Farsan + 2 Pav", "street food,snacks,spicy", False, "Fiery sprouted moth bean curry topped with crunchy farsan, onion, coriander, and warm pav.", "Sprouted matki beans, goda masala, red chilli tarri, crunchy farsan, red onions, ladi pav", Decimal("149.00"), "/images/dishes/misal-pav.jpg", True, 14),
    ("mumbai_street", "Dabeli", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "2 Loaded Dabelis", "street food,snacks", False, "Kutchi spiced potato bun layered with sweet tamarind chutney, pomegranate, and roasted peanuts.", "Dabeli masala potato, buttered bun, tamarind-date chutney, pomegranate arils, masala peanuts", Decimal("99.00"), "/images/dishes/dabeli.jpg", True, 10),
    ("mumbai_street", "Kanda Poha", "Snacks", "West Indian", "INDIAN", "West Indian", "Mild", "Serves 1", "breakfast,snacks,healthy", False, "Fluffy flattened rice tossed with caramelized onion, peanuts, mustard seeds, and lime.", "Flattened rice flakes, sliced onions, roasted peanuts, mustard seeds, turmeric, fresh lime", Decimal("99.00"), "/images/dishes/kanda-poha.jpg", True, 12),
    ("mumbai_street", "Masala Chai", "Beverages", "West Indian", "INDIAN", "West Indian", "Mild", "250 ml Flask", "beverages,drinks,popular", False, "Bold Assam tea simmered with crushed fresh ginger, green cardamom, and whole milk.", "Assam CTC tea leaves, whole milk, crushed ginger, green cardamom, cinnamon bark, sugar", Decimal("69.00"), "/images/dishes/masala-chai.jpg", True, 6),

    # Gujarat Thali House (4)
    ("gujarat_thali", "Gujarati Thali", "Thalis", "West Indian", "INDIAN", "West Indian", "Mild", "Complete Meal for 1", "thali,signature,popular", True, "Khaman dhokla, sweet-tangy dal, shaak, kadhi, phulkas, jeera rice, papad, and shrikhand.", "Sweet-tangy dal, Gujarati kadhi, seasonal shaak, phulkas, jeera rice, dhokla, shrikhand", Decimal("299.00"), "/images/dishes/gujarati-thali.jpg", True, 20),
    ("gujarat_thali", "Khaman Dhokla", "Snacks", "West Indian", "INDIAN", "West Indian", "Mild", "6 Pieces + Green Chutney", "snacks,street food,healthy", False, "Steamed airy gram flour squares tempered with mustard seeds, curry leaves, and coconut.", "Steamed besan batter, mustard seeds, slit green chillies, curry leaves, grated coconut", Decimal("119.00"), "/images/dishes/khaman-dhokla.jpg", True, 12),
    ("gujarat_thali", "Dal Baati Churma", "Thalis", "West Indian", "INDIAN", "West Indian", "Medium", "3 Baatis + Dal + Churma", "thali,traditional,popular", True, "Ghee-dipped baked wheat balls paired with five-lentil Rajasthani dal and sweet almond churma.", "Baked whole wheat baati, cow ghee, panchmel dal, jaggery wheat churma, almonds", Decimal("279.00"), "/images/dishes/dal-baati-churma.jpg", True, 24),
    ("gujarat_thali", "Puran Poli", "Desserts", "West Indian", "INDIAN", "West Indian", "Mild", "2 Warm Polis + Ghee", "desserts,sweets,traditional", False, "Paper-thin flatbreads filled with warm cardamom-jaggery chana dal paste brushed with ghee.", "Soft wheat dough, sweet chana dal puran, jaggery, nutmeg, cardamom, pure ghee", Decimal("159.00"), "/images/dishes/puran-poli.jpg", True, 15),

    # ── International Dishes (16) ────────────────────────────────────────────
    # Seoul Kitchen (4)
    ("seoul_kitchen", "Korean Fried Chicken", "International", "Korean", "INTERNATIONAL", "Korean", "Spicy", "6 Glazed Pieces", "international,popular,spicy", True, "Extra-crispy double-fried chicken glazed in sweet and fiery gochujang-garlic sauce.", "Double-fried chicken, gochujang glaze, honey, minced garlic, toasted white sesame, scallions", Decimal("369.00"), "dish_korean_fried_chicken", False, 22),
    ("seoul_kitchen", "Tteokbokki", "Snacks", "Korean", "INTERNATIONAL", "Korean", "Spicy", "Serves 1 Bowl", "international,street food,spicy", False, "Chewy rice cakes simmered in bold gochujang broth with toasted sesame and scallions.", "Cylindrical garaetteok rice cakes, gochujang paste, gochugaru, sesame oil, green onions", Decimal("269.00"), "/images/dishes/tteokbokki.jpg", True, 16),
    ("seoul_kitchen", "Bibimbap", "Rice & Bowls", "Korean", "INTERNATIONAL", "Korean", "Medium", "Serves 1 Stone Bowl", "international,healthy", False, "Warm rice topped with seasoned spinach, carrots, mushrooms, kimchi, and a fried egg.", "Short-grain rice, spinach, carrots, shiitake mushrooms, bean sprouts, kimchi, fried egg", Decimal("329.00"), "dish_bibimbap", False, 20),
    ("seoul_kitchen", "Korean Kimchi Fried Rice", "Rice & Bowls", "Korean", "INTERNATIONAL", "Korean", "Medium", "Serves 1", "international,comfort", False, "Wok-tossed aged kimchi rice finished with sesame oil, nori ribbons, and soft egg.", "Aged napa kimchi, day-old steamed rice, sesame oil, soy sauce, nori seaweed, soft egg", Decimal("289.00"), "/images/dishes/kimchi-fried-rice.jpg", False, 18),

    # Tokyo Bowl (3)
    ("tokyo_bowl", "Sushi Platter", "International", "Japanese", "INTERNATIONAL", "Japanese", "Mild", "8 Assorted Pieces", "international,signature", True, "Chef-curated salmon nigiri and avocado-cucumber maki served with pickled ginger and wasabi.", "Seasoned sushi rice, Atlantic salmon, avocado, cucumber, nori, pickled ginger, wasabi", Decimal("449.00"), "/images/dishes/sushi-platter.jpg", False, 22),
    ("tokyo_bowl", "Tonkotsu Ramen", "Noodles", "Japanese", "INTERNATIONAL", "Japanese", "Mild", "550 ml Broth Bowl", "international,popular,comfort", True, "Rich slow-simmered broth with springy noodles, soft-boiled egg, charred corn, and scallions.", "Slow-simmered broth, alkaline ramen noodles, ajitsuke egg, sweet corn, nori, scallions", Decimal("389.00"), "dish_truffle_ramen", False, 24),
    ("tokyo_bowl", "Japanese Katsu Curry", "Rice & Bowls", "Japanese", "INTERNATIONAL", "Japanese", "Mild", "Serves 1", "international,comfort", False, "Golden panko cutlet paired with aromatic velvety Japanese curry over sticky short-grain rice.", "Panko-crusted chicken cutlet, Japanese roux curry, carrots, potatoes, short-grain rice", Decimal("359.00"), "/images/dishes/japanese-katsu-curry.jpg", False, 22),

    # Beijing Wok (3)
    ("beijing_wok", "Veg Hakka Noodles", "Noodles", "Chinese", "INTERNATIONAL", "Chinese", "Mild", "Serves 1–2", "international,popular,snacks", False, "High-flame wok-tossed noodles with crisp bell peppers, cabbage, carrot, and light soy.", "Boiled wheat noodles, bell peppers, shredded cabbage, julienned carrots, light soy, garlic", Decimal("229.00"), "/images/dishes/veg-hakka-noodles.jpg", True, 16),
    ("beijing_wok", "Schezwan Fried Rice", "Rice & Bowls", "Chinese", "INTERNATIONAL", "Chinese", "Spicy", "Serves 1–2", "international,spicy", False, "Fragrant long-grain rice tossed with fiery roasted red chilli schezwan sauce and scallions.", "Long-grain rice, fiery red chilli-garlic schezwan sauce, celery, beans, spring onions", Decimal("239.00"), "/images/dishes/schezwan-fried-rice.jpg", True, 16),
    ("beijing_wok", "Veg Manchurian", "Snacks", "Chinese", "INTERNATIONAL", "Chinese", "Medium", "8 Crispy Balls in Gravy", "international,snacks,popular", False, "Crisp vegetable dumplings coated in garlicky soy-ginger sauce with spring onion.", "Grated cabbage-carrot balls, dark soy sauce, minced ginger-garlic, green chillies, scallions", Decimal("219.00"), "/images/dishes/veg-manchurian.jpg", True, 18),

    # Little Italy (3)
    ("little_italy", "Margherita Pizza", "Pizza", "Italian", "INTERNATIONAL", "Italian", "Mild", "10-inch Sourdough", "international,popular", False, "Wood-fired sourdough base topped with San Marzano tomato sauce, mozzarella, and fresh basil.", "Sourdough pizza dough, San Marzano tomatoes, fior di latte mozzarella, fresh basil, olive oil", Decimal("349.00"), "dish_margherita_pizza", True, 20),
    ("little_italy", "Alfredo Pasta", "International", "Italian", "INTERNATIONAL", "Italian", "Mild", "Serves 1 + Garlic Bread", "international,comfort", False, "Silky fettuccine tossed in parmesan cream, roasted garlic, mushrooms, and cracked pepper.", "Fettuccine pasta, aged parmesan, heavy cream, button mushrooms, roasted garlic, parsley", Decimal("329.00"), "/images/dishes/alfredo-pasta.jpg", True, 18),
    ("little_italy", "Classic Lasagna", "International", "Italian", "INTERNATIONAL", "Italian", "Mild", "Baked Portion", "international,comfort", False, "Layered pasta sheets baked with slow tomato sauce, herb ricotta, and golden mozzarella.", "Fresh pasta sheets, slow-simmered tomato ragu, herb ricotta, mozzarella, oregano, basil", Decimal("379.00"), "/images/dishes/classic-lasagna.jpg", True, 25),

    # Mexican Fiesta (3)
    ("mexican_fiesta", "Street Tacos", "International", "Mexican", "INTERNATIONAL", "Mexican", "Medium", "3 Soft Corn Tacos", "international,snacks,popular", False, "Charred corn, black beans, pico de gallo, jalapeño salsa, and lime crema in warm tortillas.", "Soft corn tortillas, charred sweet corn, black beans, pico de gallo, jalapeño, lime crema", Decimal("279.00"), "/images/dishes/street-tacos.jpg", True, 16),
    ("mexican_fiesta", "Burrito Bowl", "Rice & Bowls", "Mexican", "INTERNATIONAL", "Mexican", "Medium", "Serves 1 Loaded Bowl", "international,healthy", False, "Cilantro-lime rice stacked with seasoned beans, fajita peppers, corn salsa, and guacamole.", "Cilantro-lime rice, black beans, fajita bell peppers, roasted corn salsa, avocado guacamole", Decimal("319.00"), "/images/dishes/burrito-bowl.jpg", True, 18),
    ("mexican_fiesta", "Cheese Quesadilla", "Snacks", "Mexican", "INTERNATIONAL", "Mexican", "Mild", "4 Grilled Triangles", "international,snacks", False, "Griddled flour tortilla stuffed with melted cheddar, sweet corn, and smoky chipotle salsa.", "Flour tortilla, sharp cheddar blend, sweet corn, bell peppers, smoky chipotle salsa", Decimal("259.00"), "/images/dishes/cheese-quesadilla.jpg", True, 14),

    # ── Expanded Indian Street Food (16 new regional dishes -> 21 total) ────
    ("delhi_darbar", "Pani Puri", "Street Food", "North Indian", "INDIAN", "North Indian", "Spicy", "8 Puris + Mint Water", "street food,chaat,popular", True, "Crisp hollow semolina puris filled with spiced potato, chickpeas, and chilled mint-tamarind water.", "Semolina puris, boiled potato, black chickpeas, mint-coriander water, tamarind chutney, chaat masala", Decimal("59.00"), "/images/dishes/pani-puri.jpg", True, 8),
    ("delhi_darbar", "Aloo Tikki Chaat", "Street Food", "North Indian", "INDIAN", "North Indian", "Medium", "2 Crispy Tikkis + Curd", "street food,chaat,popular", True, "Crisp griddled potato patties smothered with spiced chickpea masala, chilled yogurt, and twin chutneys.", "Crisp potato tikkis, chana masala, whisked sweet curd, tamarind chutney, mint chutney, pomegranate", Decimal("89.00"), "/images/dishes/aloo-tikki-chaat.jpg", True, 12),
    ("punjab_dhaba", "Chole Kulche", "Street Food", "North Indian", "INDIAN", "North Indian", "Medium", "2 Buttered Kulches + Chole", "street food,lunch,popular", False, "Tangy Delhi-style matar chole seasoned with roasted cumin and lime paired with soft toasted kulches.", "White dried peas, onion, tomato, ginger juliennes, roasted cumin, lime, soft kulcha bread", Decimal("129.00"), "/images/dishes/chole-kulche.jpg", True, 14),
    ("delhi_darbar", "Dahi Bhalla", "Street Food", "North Indian", "INDIAN", "North Indian", "Mild", "2 Bhallas + Chilled Curd", "street food,chaat,cooling", False, "Soft soaked lentil dumplings drenched in creamy sweetened yogurt, saunth, and roasted cumin.", "Urad dal bhallas, thick sweet yogurt, tamarind-ginger saunth, mint chutney, cumin powder, sev", Decimal("99.00"), "/images/dishes/dahi-bhalla.jpg", True, 10),
    ("delhi_darbar", "Ram Ladoo", "Street Food", "North Indian", "INDIAN", "North Indian", "Medium", "6 Fritters + Radish Slaw", "street food,snacks,winter", False, "Golden crisp moong-dal fritters topped with grated white radish, chaat masala, and fiery green chutney.", "Moong dal batter, chana dal, grated mooli radish, green coriander-chilli chutney, chaat masala", Decimal("79.00"), "/images/dishes/ram-ladoo.jpg", True, 12),
    ("bangalore_darshini", "Masala Puri", "Street Food", "South Indian", "INDIAN", "South Indian", "Spicy", "1 Loaded Chaat Plate", "street food,chaat,popular", True, "Crushed crisp puris drenched in hot aromatic green-pea gravy with raw onion, carrot, and crunchy sev.", "Crushed golgappa puris, spiced green peas gravy, chopped onions, grated carrot, coriander, sev", Decimal("79.00"), "/images/dishes/masala-puri.jpg", True, 10),
    ("hyderabad_biryani", "Mirchi Bajji", "Street Food", "South Indian", "INDIAN", "South Indian", "Spicy", "4 Stuffed Bajjis", "street food,snacks,spicy", False, "Mild green chillies dipped in carom-spiced gram flour batter, fried golden, and stuffed with tangy onion.", "Long green chillies, besan gram flour, ajwain, chopped red onion, lemon juice, roasted peanut", Decimal("69.00"), "/images/dishes/mirchi-bajji.jpg", True, 10),
    ("chennai_tiffin", "Punugulu", "Street Food", "South Indian", "INDIAN", "South Indian", "Medium", "10 Crisp Bites + Chutney", "street food,snacks,popular", False, "Crunchy golden Andhra rice-lentil dumplings fried crisp outside and pillowy inside with ginger chutney.", "Fermented dosa batter, green chillies, cumin seeds, curry leaves, onion, red ginger chutney", Decimal("85.00"), "/images/dishes/punugulu.jpg", True, 12),
    ("chennai_tiffin", "Egg Bonda", "Street Food", "South Indian", "INDIAN", "South Indian", "Medium", "2 Halved Bondas + Chutney", "street food,snacks,non-veg", False, "Hard-boiled eggs coated in turmeric-chilli gram flour batter and served hot with spiced onion relish.", "Boiled eggs, spiced besan batter, turmeric, red chilli powder, curry leaves, onion-chilli topping", Decimal("99.00"), "/images/dishes/egg-bonda.jpg", False, 12),
    ("mumbai_street", "Sev Puri", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "6 Loaded Puris", "street food,chaat,popular", True, "Flat crisp papdis piled high with spiced potato, tomato, three chutneys, and a generous mound of nylon sev.", "Flat crisp puris, diced potato, raw onion, tomato, tamarind-garlic-mint chutneys, fine nylon sev", Decimal("89.00"), "/images/dishes/sev-puri.jpg", True, 8),
    ("mumbai_street", "Samosa Chaat", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "2 Crushed Samosas + Curd", "street food,chaat,popular", False, "Flaky spiced potato samosas crushed with hot chole, sweet tamarind glaze, cool curd, and crunchy sev.", "Spiced potato samosas, chickpea chole, sweet yogurt, tamarind chutney, mint chutney, sev", Decimal("79.00"), "/images/dishes/samosa-chaat.jpg", True, 10),
    ("gujarat_thali", "Pyaaz Kachori", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "2 Flaky Kachoris + Chutney", "street food,breakfast,snacks", False, "Rajasthani golden flaky pastry stuffed with sweet-spicy caramelized fennel onion filling and chutneys.", "Flaky pastry shell, caramelized red onion, fennel seeds, hing, coriander seeds, tamarind chutney", Decimal("69.00"), "/images/dishes/pyaaz-kachori.jpg", True, 10),
    ("mumbai_street", "Bread Pakora", "Street Food", "West Indian", "INDIAN", "West Indian", "Medium", "2 Triangles + Green Chutney", "street food,breakfast,snacks", False, "White bread sandwiches filled with masala potato, dipped in crisp besan batter, and served piping hot.", "Sandwich bread, spiced potato filling, green chutney layer, ajwain gram flour batter", Decimal("75.00"), "/images/dishes/bread-pakora.jpg", True, 12),
    ("kolkata_kitchen", "Kolkata Puchka", "Street Food", "East Indian", "INDIAN", "East Indian", "Spicy", "8 Puchkas + Tetul Jol", "street food,chaat,popular", True, "Crisp wheat puchkas packed with tangy bhaja-masala potato mash and fiery tamarind-gondhoraj lime water.", "Atta wheat puchkas, mashed potato, kala chana, bhaja masala, tamarind water, gondhoraj lime", Decimal("69.00"), "/images/dishes/kolkata-puchka.jpg", True, 8),
    ("kolkata_kitchen", "Kolkata Kathi Roll", "Street Food", "East Indian", "INDIAN", "East Indian", "Medium", "1 Double-Egg Chicken Roll", "street food,popular,non-veg", True, "Flaky egg-washed paratha wrapped around smoky chargrilled chicken tikka, crisp onion, and green chilli.", "Egg-coated flaky paratha, marinated chicken tikka, sliced red onion, lime juice, green chilli, kasundi", Decimal("149.00"), "/images/dishes/kolkata-kathi-roll.jpg", False, 15),
    ("kolkata_kitchen", "Jhal Muri", "Street Food", "East Indian", "INDIAN", "East Indian", "Spicy", "1 Cone Bowl", "street food,snacks,light", False, "Crunchy puffed rice tossed with pungent mustard oil, roasted peanuts, chanachur, cucumber, and fresh lime.", "Puffed rice muri, mustard oil, chanachur mix, roasted peanuts, boiled potato, cucumber, green chilli", Decimal("59.00"), "/images/dishes/jhal-muri.jpg", True, 6),
]

_ALL_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _default_schedule_for_item(name: str, category: str, tags: str) -> str:
    import json

    n = name.lower()
    c = category.lower()
    t = tags.lower()
    if any(k in n for k in ("pyaaz kachori", "bread pakora", "samosa")):
        return json.dumps([
            {"days": _ALL_DAYS, "start": "07:30", "end": "11:30", "label": "Breakfast"},
            {"days": _ALL_DAYS, "start": "16:00", "end": "20:30", "label": "Evening Snacks"},
        ])
    if any(k in n for k in ("chole kulche", "chole bhature", "misal pav", "pav bhaji")):
        return json.dumps([
            {"days": _ALL_DAYS, "start": "11:30", "end": "15:30", "label": "Lunch"},
            {"days": _ALL_DAYS, "start": "16:00", "end": "21:30", "label": "Evening Snacks"},
        ])
    if "kathi roll" in n:
        return json.dumps([{"days": _ALL_DAYS, "start": "16:00", "end": "23:00", "label": "Evening & Dinner"}])
    if c == "street food":
        return json.dumps([{"days": _ALL_DAYS, "start": "16:00", "end": "21:00", "label": "Evening Snacks"}])
    if c == "tiffin & dosas" or "breakfast" in t or "poha" in n:
        return json.dumps([
            {"days": _ALL_DAYS, "start": "07:00", "end": "11:00", "label": "Breakfast"},
            {"days": _ALL_DAYS, "start": "17:00", "end": "22:00", "label": "Evening Tiffin"},
        ])
    if c == "thalis":
        return json.dumps([
            {"days": _ALL_DAYS, "start": "11:30", "end": "15:30", "label": "Lunch"},
            {"days": _ALL_DAYS, "start": "18:30", "end": "22:30", "label": "Dinner"},
        ])
    if c in ("biryani", "curries"):
        return json.dumps([
            {"days": _ALL_DAYS, "start": "11:30", "end": "15:30", "label": "Lunch"},
            {"days": _ALL_DAYS, "start": "18:30", "end": "23:00", "label": "Dinner"},
        ])
    return ""


def seed_demo_data() -> dict:
    """Idempotently seed demo users, 15 restaurants (10 Indian / 5 International),
    80 menu items (64 Indian / 16 International = 80% / 20%) including 21 Street Food items,
    unique real photo mappings, realistic availability schedules, and sample INR orders.

    Safely updates existing seeded menu items' image mappings, ingredients, and descriptions
    without dropping tables or breaking order_items foreign keys.
    """
    configured_password = (
        current_app.config.get("DEMO_USER_PASSWORD") if has_app_context() else None
    )
    env_password = (os.getenv("DEMO_USER_PASSWORD") or "").strip() or None
    demo_password = (configured_password or env_password or "DemoPass@2026").strip()
    created_counts = {"users": 0, "restaurants": 0, "menu_items": 0, "updated_items": 0, "orders": 0}

    user_repo = UserRepository()
    restaurant_repo = RestaurantRepository()
    order_repo = OrderRepository()
    delivery_repo = DeliveryRepository()

    def get_or_create_user(full_name: str, email: str, role: str, phone: str, address: str) -> User:
        user = user_repo.get_by_email(email)
        if user:
            return user
        user = User(
            full_name=full_name,
            email=email,
            role=role,
            phone=phone,
            address=address,
            is_demo=True,
        )
        user.set_password(demo_password)
        saved = user_repo.save(user)
        created_counts["users"] += 1
        return saved

    customer = get_or_create_user(
        "Aarav Sharma (Demo)",
        "customer@demo.local",
        UserRole.CUSTOMER.value,
        "+91 98765 01001",
        "42 Jubilee Hills, Road No. 36, Hyderabad",
    )
    partner = get_or_create_user(
        "Rohan Verma (Demo)",
        "delivery@demo.local",
        UserRole.DELIVERY_PARTNER.value,
        "+91 98765 03003",
        "Kondapur Hub, Hyderabad",
    )

    owner_names = {
        "restaurant@demo.local": ("Meera Reddy (Demo)", "+91 98765 02002"),
        "delhi@demo.local": ("Vikram Malhotra (Demo)", "+91 98765 02005"),
        "bangalore@demo.local": ("Ananya Rao (Demo)", "+91 98765 02006"),
        "udupi@demo.local": ("Prakash Bhat (Demo)", "+91 98765 02007"),
        "hyderabad@demo.local": ("Farhan Siddiqui (Demo)", "+91 98765 02008"),
        "chennai@demo.local": ("Karthik Sundaram (Demo)", "+91 98765 02009"),
        "kerala@demo.local": ("Divya Nair (Demo)", "+91 98765 02010"),
        "kolkata@demo.local": ("Subhajit Sen (Demo)", "+91 98765 02011"),
        "mumbai@demo.local": ("Siddharth Kulkarni (Demo)", "+91 98765 02012"),
        "gujarat@demo.local": ("Neha Patel (Demo)", "+91 98765 02013"),
        "seoul@demo.local": ("Min-Jun Park (Demo)", "+91 98765 02014"),
        "tokyo@demo.local": ("Kenji Sato (Demo)", "+91 98765 02004"),
        "beijing@demo.local": ("Wei Chen (Demo)", "+91 98765 02015"),
        "forno@demo.local": ("Luca Moretti (Demo)", "+91 98765 02003"),
        "mexican@demo.local": ("Mateo Alvarez (Demo)", "+91 98765 02016"),
    }

    rest_by_key: dict[str, Restaurant] = {}
    for entry in RESTAURANT_SEED_DATA:
        o_name, o_phone = owner_names[entry["owner_email"]]
        owner = get_or_create_user(
            o_name,
            entry["owner_email"],
            UserRole.RESTAURANT.value,
            o_phone,
            entry["address"],
        )
        rest_id = f"rst_{entry['key']}"
        rest = restaurant_repo.get_by_id(rest_id, include_menu=False) or restaurant_repo.get_by_owner(
            owner.id, include_menu=False
        )
        if not rest:
            rest = restaurant_repo.save(
                Restaurant(
                    id=rest_id,
                    owner_id=owner.id,
                    name=entry["name"],
                    cuisine=entry["cuisine"],
                    cuisine_origin=entry["cuisine_origin"],
                    region=entry["region"],
                    country_or_state=entry["country_or_state"],
                    description=entry["description"],
                    address=entry["address"],
                    phone=entry["phone"],
                    image_url=entry["image_url"],
                    rating=entry["rating"],
                    delivery_time_mins=entry["delivery_time_mins"],
                    is_open=True,
                )
            )
            created_counts["restaurants"] += 1
        elif owner.is_demo and rest.image_url != entry["image_url"]:
            rest.image_url = entry["image_url"]
            rest = restaurant_repo.save(rest)
        rest_by_key[entry["key"]] = rest

    items_by_name: dict[str, MenuItem] = {}
    existing_menus_cache: dict[str, list[MenuItem]] = {
        key: restaurant_repo.get_menu_by_restaurant(rest.id)
        for key, rest in rest_by_key.items()
    }
    for idx, (
        rest_key,
        name,
        category,
        cuisine,
        origin,
        region,
        spice_level,
        portion_info,
        tags,
        is_trending,
        desc,
        ingredients,
        price,
        image_url,
        is_veg,
        prep_mins,
    ) in enumerate(MENU_SEED_DATA, start=1):
        rest = rest_by_key[rest_key]
        default_sched = _default_schedule_for_item(name, category, tags)
        existing = next(
            (i for i in existing_menus_cache[rest_key] if i.name.strip().lower() == name.lower()),
            None,
        )
        if not existing:
            saved_item = restaurant_repo.save(
                MenuItem(
                    id=f"mnu_{idx:03d}",
                    restaurant_id=rest.id,
                    name=name,
                    category=category,
                    cuisine=cuisine,
                    cuisine_origin=origin,
                    region=region,
                    spice_level=spice_level,
                    portion_info=portion_info,
                    tags=tags,
                    is_trending=is_trending,
                    description=desc,
                    ingredients=ingredients,
                    price=float(price),
                    image_url=image_url,
                    is_veg=is_veg,
                    is_available=True,
                    availability_schedule=default_sched,
                    prep_minutes=prep_mins,
                )
            )
            existing_menus_cache[rest_key].append(saved_item)
            existing = saved_item
            created_counts["menu_items"] += 1
        else:
            changed = False
            if existing.image_url != image_url:
                existing.image_url = image_url
                changed = True
            if existing.ingredients != ingredients:
                existing.ingredients = ingredients
                changed = True
            if existing.description != desc:
                existing.description = desc
                changed = True
            if existing.cuisine_origin != origin or existing.region != region:
                existing.cuisine_origin = origin
                existing.region = region
                changed = True
            if not (existing.availability_schedule or "").strip() and default_sched:
                existing.availability_schedule = default_sched
                changed = True
            if changed:
                existing = restaurant_repo.save(existing)
                created_counts["updated_items"] += 1
        items_by_name[name] = existing

    existing_order_numbers = {
        o.order_number for o in order_repo.list_by_customer(customer.id)
    }

    def get_or_create_order(
        order_number: str,
        rest_key: str,
        item_name: str,
        qty: int,
        status: str,
        assign_partner: bool = False,
    ) -> None:
        if order_number in existing_order_numbers:
            return
        rest = rest_by_key[rest_key]
        menu_item = items_by_name[item_name]
        subtotal = (Decimal(str(menu_item.price)) * qty).quantize(Decimal("0.01"))
        fee = Decimal("0.00") if subtotal >= Decimal("399.00") else Decimal("39.00")
        tax = (subtotal * Decimal("0.05")).quantize(Decimal("0.01"))
        total = subtotal + fee + tax

        saved_order = order_repo.save(
            Order(
                id=f"ord_{order_number.lower().replace('-', '_')}",
                order_number=order_number,
                customer_id=customer.id,
                customer_name=customer.full_name,
                restaurant_id=rest.id,
                restaurant_name=rest.name,
                restaurant_address=rest.address,
                status=status,
                payment_method="COD",
                delivery_address=customer.address,
                contact_phone=customer.phone,
                notes="Sample demo order for SkillWallet evaluation.",
                subtotal=float(subtotal),
                delivery_fee=float(fee),
                tax=float(tax),
                total=float(total),
                items=[
                    OrderItem(
                        menu_item_id=menu_item.id,
                        item_name=menu_item.name,
                        unit_price=float(menu_item.price),
                        quantity=qty,
                        line_total=float(subtotal),
                        image_url=menu_item.image_url,
                    )
                ],
            )
        )
        if assign_partner:
            delivery_repo.save(
                Delivery(
                    id=f"dlv_{order_number.lower().replace('-', '_')}",
                    order_id=saved_order.id,
                    partner_id=partner.id,
                    partner_name=partner.full_name,
                    partner_phone=partner.phone,
                    status=(
                        DeliveryStatus.DELIVERED.value
                        if status == OrderStatus.DELIVERED.value
                        else DeliveryStatus.ASSIGNED.value
                    ),
                    pickup_address=rest.address,
                    dropoff_address=customer.address,
                    delivered_at=utcnow_iso() if status == OrderStatus.DELIVERED.value else None,
                )
            )
        existing_order_numbers.add(order_number)
        created_counts["orders"] += 1

    get_or_create_order("ORD-DEMO01", "punjab_dhaba", "Butter Chicken", 1, OrderStatus.PLACED.value)
    get_or_create_order("ORD-DEMO02", "punjab_dhaba", "Punjabi Thali", 1, OrderStatus.READY_FOR_PICKUP.value)
    get_or_create_order(
        "ORD-DEMO03",
        "punjab_dhaba",
        "Dal Makhani",
        2,
        OrderStatus.DELIVERED.value,
        assign_partner=True,
    )
    get_or_create_order("ORD-DEMO04", "bangalore_darshini", "Masala Dosa", 2, OrderStatus.ACCEPTED.value)
    get_or_create_order("ORD-DEMO05", "hyderabad_biryani", "Hyderabadi Biryani", 1, OrderStatus.READY_FOR_PICKUP.value)

    return created_counts
