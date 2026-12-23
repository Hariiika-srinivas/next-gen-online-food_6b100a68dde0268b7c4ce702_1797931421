export interface SeedRestaurant {
  key: string;
  ownerEmail: string;
  name: string;
  cuisine: string;
  cuisineOrigin: 'INDIAN' | 'INTERNATIONAL';
  region: string;
  countryOrState: string;
  description: string;
  address: string;
  phone: string;
  imageUrl: string;
  rating: number;
  deliveryTimeMins: number;
}

export interface SeedMenuItem {
  restKey: string;
  name: string;
  category: string;
  cuisine: string;
  cuisineOrigin: 'INDIAN' | 'INTERNATIONAL';
  region: string;
  spiceLevel: string;
  portionInfo: string;
  tags: string;
  isTrending: boolean;
  description: string;
  ingredients: string;
  price: number;
  imageUrl: string;
  isVeg: boolean;
  prepMinutes: number;
  availabilitySchedule?: string;
}

const ALL_DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];

export function defaultScheduleForItem(item: {
  name: string;
  category: string;
  tags: string;
  availabilitySchedule?: string;
}): string {
  if (item.availabilitySchedule !== undefined) return item.availabilitySchedule;
  const name = item.name.toLowerCase();
  const cat = item.category.toLowerCase();
  const tags = item.tags.toLowerCase();

  // Specific multi-window breakfast + evening snacks
  if (name.includes('pyaaz kachori') || name.includes('bread pakora') || name.includes('samosa')) {
    return JSON.stringify([
      { days: ALL_DAYS, start: '07:30', end: '11:30', label: 'Breakfast' },
      { days: ALL_DAYS, start: '16:00', end: '20:30', label: 'Evening Snacks' },
    ]);
  }
  if (name.includes('chole kulche') || name.includes('chole bhature') || name.includes('misal pav') || name.includes('pav bhaji')) {
    return JSON.stringify([
      { days: ALL_DAYS, start: '11:30', end: '15:30', label: 'Lunch' },
      { days: ALL_DAYS, start: '16:00', end: '21:30', label: 'Evening Snacks' },
    ]);
  }
  if (name.includes('kathi roll')) {
    return JSON.stringify([
      { days: ALL_DAYS, start: '16:00', end: '23:00', label: 'Evening & Dinner' },
    ]);
  }
  if (cat === 'street food') {
    return JSON.stringify([
      { days: ALL_DAYS, start: '16:00', end: '21:00', label: 'Evening Snacks' },
    ]);
  }
  if (cat === 'tiffin & dosas' || tags.includes('breakfast') || name.includes('poha')) {
    return JSON.stringify([
      { days: ALL_DAYS, start: '07:00', end: '11:00', label: 'Breakfast' },
      { days: ALL_DAYS, start: '17:00', end: '22:00', label: 'Evening Tiffin' },
    ]);
  }
  if (cat === 'thalis') {
    return JSON.stringify([
      { days: ALL_DAYS, start: '11:30', end: '15:30', label: 'Lunch' },
      { days: ALL_DAYS, start: '18:30', end: '22:30', label: 'Dinner' },
    ]);
  }
  if (cat === 'biryani' || cat === 'curries') {
    return JSON.stringify([
      { days: ALL_DAYS, start: '11:30', end: '15:30', label: 'Lunch' },
      { days: ALL_DAYS, start: '18:30', end: '23:00', label: 'Dinner' },
    ]);
  }
  // Snacks, beverages, desserts, and global bowls available all day during restaurant hours
  return '';
}

export const OWNER_DIRECTORY: Record<string, { fullName: string; phone: string }> = {
  'restaurant@demo.local': { fullName: 'Meera Reddy (Demo)', phone: '+91 98765 02002' },
  'delhi@demo.local': { fullName: 'Vikram Malhotra (Demo)', phone: '+91 98765 02005' },
  'bangalore@demo.local': { fullName: 'Ananya Rao (Demo)', phone: '+91 98765 02006' },
  'udupi@demo.local': { fullName: 'Prakash Bhat (Demo)', phone: '+91 98765 02007' },
  'hyderabad@demo.local': { fullName: 'Farhan Siddiqui (Demo)', phone: '+91 98765 02008' },
  'chennai@demo.local': { fullName: 'Karthik Sundaram (Demo)', phone: '+91 98765 02009' },
  'kerala@demo.local': { fullName: 'Divya Nair (Demo)', phone: '+91 98765 02010' },
  'kolkata@demo.local': { fullName: 'Subhajit Sen (Demo)', phone: '+91 98765 02011' },
  'mumbai@demo.local': { fullName: 'Siddharth Kulkarni (Demo)', phone: '+91 98765 02012' },
  'gujarat@demo.local': { fullName: 'Neha Patel (Demo)', phone: '+91 98765 02013' },
  'seoul@demo.local': { fullName: 'Min-Jun Park (Demo)', phone: '+91 98765 02014' },
  'tokyo@demo.local': { fullName: 'Kenji Sato (Demo)', phone: '+91 98765 02004' },
  'beijing@demo.local': { fullName: 'Wei Chen (Demo)', phone: '+91 98765 02015' },
  'forno@demo.local': { fullName: 'Luca Moretti (Demo)', phone: '+91 98765 02003' },
  'mexican@demo.local': { fullName: 'Mateo Alvarez (Demo)', phone: '+91 98765 02016' },
};

// 15 restaurants (10 Indian / 5 International), each with a UNIQUE cover image
export const RESTAURANT_SEED_DATA: SeedRestaurant[] = [
  {
    key: 'punjab_dhaba',
    ownerEmail: 'restaurant@demo.local',
    name: 'Punjab Dhaba',
    cuisine: 'North Indian',
    cuisineOrigin: 'INDIAN',
    region: 'North Indian',
    countryOrState: 'Punjab',
    description: 'Slow-simmered black dals, tandoor breads, and rich Amritsari curries cooked in brass handis.',
    address: '18 Banjara Hills, Road No. 12, Hyderabad',
    phone: '+91 40 2335 1101',
    imageUrl: 'dish_butter_chicken',
    rating: 4.8,
    deliveryTimeMins: 28,
  },
  {
    key: 'delhi_darbar',
    ownerEmail: 'delhi@demo.local',
    name: 'Delhi Darbar',
    cuisine: 'North Indian',
    cuisineOrigin: 'INDIAN',
    region: 'North Indian',
    countryOrState: 'Delhi',
    description: 'Mughlai gravies, velvety paneer curries, homestyle rajma chawal, and thick mango lassi.',
    address: '42 Connaught Arcade, Jubilee Hills, Hyderabad',
    phone: '+91 40 2335 1102',
    imageUrl: 'dish_paneer_tikka',
    rating: 4.7,
    deliveryTimeMins: 26,
  },
  {
    key: 'bangalore_darshini',
    ownerEmail: 'bangalore@demo.local',
    name: 'Bangalore Darshini',
    cuisine: 'South Indian',
    cuisineOrigin: 'INDIAN',
    region: 'South Indian',
    countryOrState: 'Karnataka',
    description: 'Crisp fermented dosas, fluffy idlis, golden medu vadas, and roasted coconut chutney.',
    address: '11 Indiranagar Lane, Madhapur, Hyderabad',
    phone: '+91 40 2335 1103',
    imageUrl: 'dish_masala_dosa',
    rating: 4.9,
    deliveryTimeMins: 20,
  },
  {
    key: 'udupi_upahar',
    ownerEmail: 'udupi@demo.local',
    name: 'Udupi Upahar',
    cuisine: 'South Indian',
    cuisineOrigin: 'INDIAN',
    region: 'South Indian',
    countryOrState: 'Karnataka',
    description: 'Classic Udupi comfort bowls, brass-cup filter coffee, and ghee-rich Mysore sweets.',
    address: '9 Temple Street, Kondapur, Hyderabad',
    phone: '+91 40 2335 1104',
    imageUrl: '/images/dishes/bisi-bele-bath.jpg',
    rating: 4.6,
    deliveryTimeMins: 24,
  },
  {
    key: 'hyderabad_biryani',
    ownerEmail: 'hyderabad@demo.local',
    name: 'Hyderabad Biryani House',
    cuisine: 'South Indian',
    cuisineOrigin: 'INDIAN',
    region: 'South Indian',
    countryOrState: 'Telangana',
    description: 'Kacchi dum biryani sealed in dough with aged saffron basmati, fried onions, and mirchi salan.',
    address: '66 Charminar Plaza, Begumpet, Hyderabad',
    phone: '+91 40 2335 1105',
    imageUrl: 'dish_hyderabadi_biryani',
    rating: 4.9,
    deliveryTimeMins: 32,
  },
  {
    key: 'chennai_tiffin',
    ownerEmail: 'chennai@demo.local',
    name: 'Chennai Tiffin Centre',
    cuisine: 'South Indian',
    cuisineOrigin: 'INDIAN',
    region: 'South Indian',
    countryOrState: 'Tamil Nadu',
    description: 'Ghee roast paper dosas, pepper-spiced Kanchipuram idlis, and aromatic rasam vada.',
    address: '25 Marina Court, Gachibowli, Hyderabad',
    phone: '+91 40 2335 1106',
    imageUrl: '/images/dishes/ghee-roast-dosa.jpg',
    rating: 4.7,
    deliveryTimeMins: 22,
  },
  {
    key: 'kerala_spice',
    ownerEmail: 'kerala@demo.local',
    name: 'Kerala Spice Garden',
    cuisine: 'South Indian',
    cuisineOrigin: 'INDIAN',
    region: 'South Indian',
    countryOrState: 'Kerala',
    description: 'Lacy appams with coconut stew, flaky Malabar parottas, and coastal fish curries.',
    address: '71 Malabar Road, Financial District, Hyderabad',
    phone: '+91 40 2335 1107',
    imageUrl: '/images/dishes/goan-fish-curry.jpg',
    rating: 4.7,
    deliveryTimeMins: 30,
  },
  {
    key: 'kolkata_kitchen',
    ownerEmail: 'kolkata@demo.local',
    name: 'Kolkata Kitchen',
    cuisine: 'East Indian',
    cuisineOrigin: 'INDIAN',
    region: 'East Indian',
    countryOrState: 'West Bengal',
    description: 'Fragrant Kolkata biryani, mustard fish curries, puffy luchis, and classic chhena sweets.',
    address: '33 Park Street Annex, Film Nagar, Hyderabad',
    phone: '+91 40 2335 1108',
    imageUrl: 'dish_kolkata_biryani',
    rating: 4.8,
    deliveryTimeMins: 34,
  },
  {
    key: 'mumbai_street',
    ownerEmail: 'mumbai@demo.local',
    name: 'Mumbai Street Eats',
    cuisine: 'West Indian',
    cuisineOrigin: 'INDIAN',
    region: 'West Indian',
    countryOrState: 'Maharashtra',
    description: 'Buttery pav bhaji, crisp vada pav, spicy misal, Kutchi dabeli, and cutting masala chai.',
    address: '14 Marine Walk, Hitech City, Hyderabad',
    phone: '+91 40 2335 1109',
    imageUrl: 'dish_pav_bhaji',
    rating: 4.8,
    deliveryTimeMins: 21,
  },
  {
    key: 'gujarat_thali',
    ownerEmail: 'gujarat@demo.local',
    name: 'Gujarat Thali House',
    cuisine: 'West Indian',
    cuisineOrigin: 'INDIAN',
    region: 'West Indian',
    countryOrState: 'Gujarat',
    description: 'Wholesome vegetarian thalis, spongy khaman dhokla, dal baati churma, and warm puran poli.',
    address: '58 Sabarmati Square, Somajiguda, Hyderabad',
    phone: '+91 40 2335 1110',
    imageUrl: '/images/dishes/gujarati-thali.jpg',
    rating: 4.7,
    deliveryTimeMins: 27,
  },
  {
    key: 'seoul_kitchen',
    ownerEmail: 'seoul@demo.local',
    name: 'Seoul Kitchen',
    cuisine: 'Korean',
    cuisineOrigin: 'INTERNATIONAL',
    region: 'Korean',
    countryOrState: 'South Korea',
    description: 'Double-fried gochujang chicken, chewy tteokbokki, sizzling bibimbap, and kimchi rice.',
    address: '102 Han River Block, Madhapur, Hyderabad',
    phone: '+91 40 2335 2201',
    imageUrl: 'dish_korean_fried_chicken',
    rating: 4.7,
    deliveryTimeMins: 29,
  },
  {
    key: 'tokyo_bowl',
    ownerEmail: 'tokyo@demo.local',
    name: 'Tokyo Bowl',
    cuisine: 'Japanese',
    cuisineOrigin: 'INTERNATIONAL',
    region: 'Japanese',
    countryOrState: 'Japan',
    description: 'Fresh nigiri and maki platters, slow-simmered tonkotsu ramen, and crispy katsu curry.',
    address: '104 Gachibowli Financial District, Hyderabad',
    phone: '+91 40 2335 2202',
    imageUrl: 'dish_truffle_ramen',
    rating: 4.6,
    deliveryTimeMins: 32,
  },
  {
    key: 'beijing_wok',
    ownerEmail: 'beijing@demo.local',
    name: 'Beijing Wok',
    cuisine: 'Chinese',
    cuisineOrigin: 'INTERNATIONAL',
    region: 'Chinese',
    countryOrState: 'China',
    description: 'High-flame wok noodles, bold schezwan fried rice, and crispy vegetable manchurian.',
    address: '89 Lotus Arcade, Kukatpally, Hyderabad',
    phone: '+91 40 2335 2203',
    imageUrl: '/images/dishes/hakka-noodles.jpg',
    rating: 4.5,
    deliveryTimeMins: 25,
  },
  {
    key: 'little_italy',
    ownerEmail: 'forno@demo.local',
    name: 'Little Italy',
    cuisine: 'Italian',
    cuisineOrigin: 'INTERNATIONAL',
    region: 'Italian',
    countryOrState: 'Italy',
    description: 'Stone-baked Margherita pizza, creamy fettuccine alfredo, and baked vegetable lasagna.',
    address: '77 Madhapur High Street, Hyderabad',
    phone: '+91 40 2335 2204',
    imageUrl: 'dish_margherita_pizza',
    rating: 4.6,
    deliveryTimeMins: 27,
  },
  {
    key: 'mexican_fiesta',
    ownerEmail: 'mexican@demo.local',
    name: 'Mexican Fiesta',
    cuisine: 'Mexican',
    cuisineOrigin: 'INTERNATIONAL',
    region: 'Mexican',
    countryOrState: 'Mexico',
    description: 'Grilled corn tacos, loaded cilantro-lime burrito bowls, and golden cheese quesadillas.',
    address: '64 Fiesta Plaza, Jubilee Hills, Hyderabad',
    phone: '+91 40 2335 2205',
    imageUrl: '/images/dishes/street-tacos.jpg',
    rating: 4.5,
    deliveryTimeMins: 26,
  },
];

// 48 Indian + 16 International = 64 dishes (75.0% / 25.0%)
// Every single dish has a UNIQUE image reference (15 generated JPG photos + 49 unique dish-specific SVG illustrations),
// unique description, and relevant ingredients list.
export const MENU_SEED_DATA: SeedMenuItem[] = [
  // Punjab Dhaba (6)
  { restKey: 'punjab_dhaba', name: 'Butter Chicken', category: 'Curries', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: 'Serves 2', tags: 'signature,popular,curry', isTrending: true, description: 'Char-grilled chicken simmered in buttery tomato-cashew gravy finished with kasuri methi.', ingredients: 'Tandoori chicken, vine tomatoes, cashews, cream, butter, kasuri methi, ginger-garlic', price: 349, imageUrl: 'dish_butter_chicken', isVeg: false, prepMinutes: 24 },
  { restKey: 'punjab_dhaba', name: 'Dal Makhani', category: 'Curries', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: 'Serves 2', tags: 'signature,popular,comfort', isTrending: true, description: 'Whole urad lentils slow-cooked overnight with butter, ginger, and fresh cream.', ingredients: 'Whole black urad dal, red kidney beans, white butter, tomato puree, cream, ginger', price: 269, imageUrl: 'dish_dal_makhani', isVeg: true, prepMinutes: 20 },
  { restKey: 'punjab_dhaba', name: 'Chole Bhature', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: '2 Bhaturas + Chole', tags: 'street food,snacks,popular', isTrending: true, description: 'Tangy Amritsari chickpea curry served with puffed golden bhature and pickled onion.', ingredients: 'Kabuli chickpeas, wheat-maida dough, anardana, black tea, amchur, pickled shallots', price: 189, imageUrl: '/images/dishes/chole-bhature.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'punjab_dhaba', name: 'Amritsari Kulcha', category: 'Breads', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: '2 Stuffed Kulchas', tags: 'snacks,breads,traditional', isTrending: false, description: 'Crisp tandoor-baked flatbread stuffed with spiced potato, herbs, and white butter.', ingredients: 'Refined flour, mashed potato, pomegranate seeds, coriander, ajwain, cultured butter', price: 169, imageUrl: '/images/dishes/amritsari-kulcha.jpg', isVeg: true, prepMinutes: 16 },
  { restKey: 'punjab_dhaba', name: 'Aloo Paratha', category: 'Breads', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: '2 Parathas + Curd', tags: 'breakfast,breads,comfort', isTrending: false, description: 'Griddle-toasted whole wheat flatbreads filled with seasoned potato and served with curd.', ingredients: 'Whole wheat atta, boiled potatoes, green chilli, cumin, fresh curd, mango pickle', price: 149, imageUrl: '/images/dishes/aloo-paratha.jpg', isVeg: true, prepMinutes: 15 },
  { restKey: 'punjab_dhaba', name: 'Punjabi Thali', category: 'Thalis', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: 'Complete Meal for 1', tags: 'thali,signature,popular', isTrending: true, description: 'Dal makhani, paneer sabzi, jeera rice, butter naan, raita, papad, and gulab jamun.', ingredients: 'Black dal, paneer curry, basmati jeera rice, tandoor naan, cucumber raita, gulab jamun', price: 319, imageUrl: 'dish_punjabi_thali', isVeg: true, prepMinutes: 22 },

  // Delhi Darbar (5)
  { restKey: 'delhi_darbar', name: 'Paneer Butter Masala', category: 'Curries', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: 'Serves 2', tags: 'signature,popular,curry', isTrending: true, description: 'Soft cottage cheese cubes in a velvety spiced tomato-butter gravy with cream swirl.', ingredients: 'Fresh malai paneer, ripe tomatoes, cashew paste, unsalted butter, cream, cardamom', price: 299, imageUrl: 'dish_paneer_tikka', isVeg: true, prepMinutes: 20 },
  { restKey: 'delhi_darbar', name: 'Rajma Chawal', category: 'Rice & Bowls', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1', tags: 'comfort,popular,lunch', isTrending: false, description: 'Slow-cooked Jammu kidney beans in tomato-ginger masala served over steamed basmati rice.', ingredients: 'Chitra rajma beans, aged basmati rice, onion-tomato masala, ginger, cumin, coriander', price: 219, imageUrl: '/images/dishes/rajma-chawal.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'delhi_darbar', name: 'Tandoori Roti', category: 'Breads', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: 'Set of 2', tags: 'breads,side', isTrending: false, description: 'Whole wheat flatbread blistered in a clay tandoor and brushed lightly with ghee.', ingredients: 'Stone-ground whole wheat flour, filtered water, sea salt, clarified cow ghee', price: 69, imageUrl: '/images/dishes/tandoori-roti.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'delhi_darbar', name: 'Butter Naan', category: 'Breads', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: 'Set of 2', tags: 'breads,side', isTrending: false, description: 'Soft leavened flatbread baked on tandoor walls and finished with salted butter.', ingredients: 'Fermented refined flour, yogurt, milk, nigella seeds, salted butter, coriander', price: 89, imageUrl: '/images/dishes/butter-naan.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'delhi_darbar', name: 'Sweet Mango Lassi', category: 'Beverages', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: '350 ml Chilled', tags: 'beverages,drinks,refreshing', isTrending: true, description: 'Thick churned curd blended with ripe Alphonso mango pulp and crushed cardamom.', ingredients: 'Set thick yogurt, Alphonso mango pulp, cane sugar, green cardamom, slivered pistachio', price: 119, imageUrl: '/images/dishes/sweet-mango-lassi.jpg', isVeg: true, prepMinutes: 6 },

  // Bangalore Darshini (5)
  { restKey: 'bangalore_darshini', name: 'Masala Dosa', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '1 Dosa + Sambar & 2 Chutneys', tags: 'signature,popular,breakfast', isTrending: true, description: 'Golden crisp fermented crepe filled with turmeric potato palya, served with coconut chutney and sambar.', ingredients: 'Fermented rice-urad batter, turmeric potato masala, curry leaves, coconut chutney, sambar', price: 139, imageUrl: 'dish_masala_dosa', isVeg: true, prepMinutes: 14 },
  { restKey: 'bangalore_darshini', name: 'Mysore Masala Dosa', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Spicy', portionInfo: '1 Dosa + Sambar & Chutney', tags: 'signature,popular,spicy', isTrending: true, description: 'Crisp red-garlic chutney layered dosa stuffed with spiced potato masala and ghee.', ingredients: 'Rice-lentil batter, Byadgi chilli-garlic chutney, spiced potato palya, cow ghee', price: 159, imageUrl: '/images/dishes/mysore-masala-dosa.jpg', isVeg: true, prepMinutes: 15 },
  { restKey: 'bangalore_darshini', name: 'Idli Sambar', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '3 Idlis + Sambar & Chutney', tags: 'breakfast,healthy,popular', isTrending: false, description: 'Steamed feather-soft rice cakes paired with drumstick sambar and fresh coconut chutney.', ingredients: 'Parboiled rice, urad dal, toor dal, drumsticks, tamarind, grated coconut, curry leaves', price: 99, imageUrl: 'dish_idli_sambar', isVeg: true, prepMinutes: 10 },
  { restKey: 'bangalore_darshini', name: 'Medu Vada', category: 'Snacks', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '2 Vadas + Sambar & Chutney', tags: 'snacks,street food,breakfast', isTrending: false, description: 'Crisp urad dal fritters spiced with curry leaves, ginger, and black peppercorns.', ingredients: 'Fluffy ground urad dal, crushed black pepper, ginger, green chillies, curry leaves', price: 109, imageUrl: '/images/dishes/medu-vada.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'bangalore_darshini', name: 'Rava Dosa', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '1 Large Dosa + Chutneys', tags: 'breakfast,crispy', isTrending: false, description: 'Lacy semolina-rice crepe studded with green chilli, cumin, onion, and cashews.', ingredients: 'Roasted sooji, rice flour, cumin seeds, chopped onions, green chillies, cashew pieces', price: 149, imageUrl: '/images/dishes/rava-dosa.jpg', isVeg: true, prepMinutes: 16 },

  // Udupi Upahar (4)
  { restKey: 'udupi_upahar', name: 'Bisi Bele Bath', category: 'Rice & Bowls', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: 'Serves 1 + Kara Boondi', tags: 'traditional,comfort', isTrending: false, description: 'Karnataka spiced rice-lentil medley tossed with seasonal vegetables, tamarind, and ghee.', ingredients: 'Sona masoori rice, toor dal, roasted spice blend, shallots, carrot, beans, kara boondi', price: 169, imageUrl: '/images/dishes/bisi-bele-bath.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'udupi_upahar', name: 'Ven Pongal', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1 + Coconut Chutney', tags: 'breakfast,comfort', isTrending: false, description: 'Warm ghee-tempered rice and moong dal scented with cumin, black pepper, and curry leaves.', ingredients: 'Short-grain rice, split yellow moong dal, whole peppercorns, cumin, cashews, ghee', price: 129, imageUrl: '/images/dishes/ven-pongal.jpg', isVeg: true, prepMinutes: 14 },
  { restKey: 'udupi_upahar', name: 'Filter Coffee', category: 'Beverages', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '200 ml Brass Decoction', tags: 'beverages,drinks,popular', isTrending: false, description: 'Strong Chikmagalur coffee decoction frothed with hot farm milk in traditional davara style.', ingredients: 'Chikmagalur arabica-chicory decoction, full-cream boiled milk, raw cane sugar', price: 79, imageUrl: '/images/dishes/filter-coffee.jpg', isVeg: true, prepMinutes: 6 },
  { restKey: 'udupi_upahar', name: 'Mysore Pak', category: 'Desserts', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '2 Pieces (120g)', tags: 'desserts,sweets,traditional', isTrending: false, description: 'Melt-in-the-mouth roasted gram flour sweet enriched with pure clarified ghee.', ingredients: 'Fine roasted besan, pure cow ghee, crystal sugar syrup, cardamom essence', price: 139, imageUrl: '/images/dishes/mysore-pak.jpg', isVeg: true, prepMinutes: 5 },

  // Hyderabad Biryani House (3)
  { restKey: 'hyderabad_biryani', name: 'Hyderabadi Biryani', category: 'Biryani', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Spicy', portionInfo: 'Serves 1–2 (650g) + Raita', tags: 'signature,popular,biryani', isTrending: true, description: 'Slow dum-cooked saffron basmati layered with spiced chicken, mint, crispy onions, and raita.', ingredients: 'Marinated chicken, aged basmati rice, saffron milk, birista onions, mint, garam masala', price: 329, imageUrl: 'dish_hyderabadi_biryani', isVeg: false, prepMinutes: 28 },
  { restKey: 'hyderabad_biryani', name: 'Mirchi Ka Salan', category: 'Curries', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: '250 ml Bowl', tags: 'curry,side,traditional', isTrending: false, description: 'Classic Hyderabadi peanut, sesame, and tamarind gravy simmered with green chillies.', ingredients: 'Bhavnagri green chillies, roasted peanuts, white sesame, dry coconut, tamarind pulp', price: 149, imageUrl: '/images/dishes/mirchi-ka-salan.jpg', isVeg: true, prepMinutes: 14 },
  { restKey: 'hyderabad_biryani', name: 'Double Ka Meetha', category: 'Desserts', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1 (160g)', tags: 'desserts,sweets,traditional', isTrending: false, description: 'Royal bread pudding soaked in saffron-cardamom rabri and garnished with toasted nuts.', ingredients: 'Ghee-toasted milk bread, saffron rabri, green cardamom, rose water, pistachios, almonds', price: 129, imageUrl: '/images/dishes/double-ka-meetha.jpg', isVeg: true, prepMinutes: 8 },

  // Chennai Tiffin Centre (3)
  { restKey: 'chennai_tiffin', name: 'Crispy Ghee Roast Dosa', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '1 Giant Cone + 3 Chutneys', tags: 'signature,breakfast,crispy', isTrending: true, description: 'Paper-thin cone dosa roasted in fragrant cow ghee served with tomato, mint, and coconut chutneys.', ingredients: 'Aged fermented batter, fragrant cow ghee, coconut, tomato-onion and mint chutneys', price: 159, imageUrl: '/images/dishes/ghee-roast-dosa.jpg', isVeg: true, prepMinutes: 14 },
  { restKey: 'chennai_tiffin', name: 'Kanchipuram Idli', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '2 Spiced Idlis + Chutney', tags: 'breakfast,traditional', isTrending: false, description: 'Traditional temple-style steamed idlis flavoured with crushed pepper, ginger, and cumin.', ingredients: 'Coarse rice-urad batter, crushed black pepper, dried ginger, cumin, cashews, curry leaves', price: 119, imageUrl: '/images/dishes/kanchipuram-idli.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'chennai_tiffin', name: 'Rasam Vada', category: 'Snacks', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: '2 Vadas in Hot Rasam', tags: 'snacks,comfort', isTrending: false, description: 'Crispy medu vadas soaked in tangy pepper-tamarind rasam finished with cilantro.', ingredients: 'Urad dal vadas, ripe tomatoes, tamarind extract, garlic, pepper-cumin powder, cilantro', price: 129, imageUrl: '/images/dishes/rasam-vada.jpg', isVeg: true, prepMinutes: 12 },

  // Kerala Spice Garden (4 — includes Goan Fish Curry for West Indian coverage)
  { restKey: 'kerala_spice', name: 'Kerala Appam & Stew', category: 'Tiffin & Dosas', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '2 Appams + Vegetable Stew', tags: 'signature,coastal,comfort', isTrending: false, description: 'Soft-centered lacy rice hoppers paired with creamy cardamom-coconut vegetable stew.', ingredients: 'Fermented rice-coconut batter, thick coconut milk, potatoes, carrots, peas, whole spices', price: 239, imageUrl: '/images/dishes/kerala-appam-stew.jpg', isVeg: true, prepMinutes: 20 },
  { restKey: 'kerala_spice', name: 'Kerala Parotta & Curry', category: 'Breads', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: '2 Flaky Parottas + Curry', tags: 'popular,coastal', isTrending: false, description: 'Layered Malabar flatbreads served alongside aromatic roasted coconut vegetable kurma.', ingredients: 'Layered flaky maida dough, roasted coconut, fennel, shallots, mixed vegetables, curry leaves', price: 229, imageUrl: '/images/dishes/kerala-parotta-curry.jpg', isVeg: true, prepMinutes: 22 },
  { restKey: 'kerala_spice', name: 'Goan Fish Curry', category: 'Curries', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Spicy', portionInfo: 'Serves 1–2 + Steamed Rice', tags: 'coastal,curry,signature', isTrending: true, description: 'Fresh coastal catch simmered in tangy kokum, roasted Kashmiri chilli, and coconut milk gravy.', ingredients: 'Kingfish steaks, fresh coconut milk, Kashmiri red chillies, kokum petals, turmeric, garlic', price: 379, imageUrl: '/images/dishes/goan-fish-curry.jpg', isVeg: false, prepMinutes: 25 },
  { restKey: 'kerala_spice', name: 'Tender Coconut Payasam', category: 'Desserts', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Mild', portionInfo: '220 ml Chilled Bowl', tags: 'desserts,sweets,beverages', isTrending: false, description: 'Silky chilled kheer crafted with tender coconut pulp, cardamom, and jaggery milk.', ingredients: 'Tender coconut flesh, reduced coconut milk, palm jaggery, cardamom, golden raisins', price: 149, imageUrl: '/images/dishes/tender-coconut-payasam.jpg', isVeg: true, prepMinutes: 6 },

  // Kolkata Kitchen (8)
  { restKey: 'kolkata_kitchen', name: 'Kolkata Biryani', category: 'Biryani', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1–2 (650g) + Egg', tags: 'signature,popular,biryani', isTrending: true, description: 'Delicate kewra-scented basmati layered with spiced chicken, soft saffron potato, and boiled egg.', ingredients: 'Basmati rice, chicken, golden spiced potato, boiled egg, kewra water, saffron, mace', price: 319, imageUrl: 'dish_kolkata_biryani', isVeg: false, prepMinutes: 28 },
  { restKey: 'kolkata_kitchen', name: 'Bengali Fish Curry', category: 'Curries', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Medium', portionInfo: 'Serves 1–2 + Rice', tags: 'signature,curry,coastal', isTrending: true, description: 'Rohu fish steaks braised in pungent yellow mustard, green chilli, and turmeric gravy.', ingredients: 'Fresh rohu steaks, yellow-black mustard paste, cold-pressed mustard oil, green chillies', price: 339, imageUrl: 'dish_bengali_fish_curry', isVeg: false, prepMinutes: 24 },
  { restKey: 'kolkata_kitchen', name: 'Luchi Aloo Dum', category: 'Snacks', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: '4 Luchis + Aloo Dum', tags: 'breakfast,snacks,traditional', isTrending: false, description: 'Golden puffed maida breads paired with slow-cooked cumin and Kashmiri chilli baby potatoes.', ingredients: 'Refined flour dough, baby potatoes, hing, roasted cumin, Kashmiri chilli, bay leaf', price: 179, imageUrl: '/images/dishes/luchi-aloo-dum.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'kolkata_kitchen', name: 'Macher Jhol', category: 'Curries', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1–2', tags: 'curry,traditional,comfort', isTrending: false, description: 'Homestyle light Bengali fish stew with potato wedges, tomato, kalonji, and fresh coriander.', ingredients: 'Rohu fish fillets, potato wedges, nigella seeds, ripe tomato, turmeric, ginger, coriander', price: 309, imageUrl: '/images/dishes/macher-jhol.jpg', isVeg: false, prepMinutes: 22 },
  { restKey: 'kolkata_kitchen', name: 'Dhokar Dalna', category: 'Curries', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Medium', portionInfo: 'Serves 1–2', tags: 'curry,traditional', isTrending: false, description: 'Crisp spiced chana dal cakes gently simmered in a fragrant ginger-cumin tomato gravy.', ingredients: 'Bengal gram lentil cakes, ginger paste, cumin, tomato puree, bay leaf, garam masala', price: 249, imageUrl: '/images/dishes/dhokar-dalna.jpg', isVeg: true, prepMinutes: 20 },
  { restKey: 'kolkata_kitchen', name: 'Mishti Doi', category: 'Desserts', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: '150 g Earthen Pot', tags: 'desserts,sweets,popular', isTrending: true, description: 'Slow-caramelized sweet Bengali yogurt set traditionally inside a breathable clay cup.', ingredients: 'Full-cream reduced milk, date palm jaggery, live yogurt culture, crushed pistachios', price: 109, imageUrl: '/images/dishes/mishti-doi.jpg', isVeg: true, prepMinutes: 5 },
  { restKey: 'kolkata_kitchen', name: 'Rasgulla', category: 'Desserts', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: '3 Pieces in Syrup', tags: 'desserts,sweets,traditional', isTrending: false, description: 'Cloud-soft cottage cheese dumplings steeped in light fragrant cardamom sugar syrup.', ingredients: 'Fresh hand-kneaded chhena, light cane sugar syrup, green cardamom pods, saffron strands', price: 99, imageUrl: '/images/dishes/rasgulla.jpg', isVeg: true, prepMinutes: 5 },
  { restKey: 'kolkata_kitchen', name: 'Chhena Poda', category: 'Desserts', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Mild', portionInfo: '2 Baked Slices', tags: 'desserts,sweets,traditional', isTrending: false, description: 'Caramelized Odisha-style baked cottage cheese cake dotted with cashews and raisins.', ingredients: 'Fresh chhena, caramelized sugar, semolina, roasted cashews, raisins, cardamom ghee', price: 149, imageUrl: '/images/dishes/chhena-poda.jpg', isVeg: true, prepMinutes: 5 },

  // Mumbai Street Eats (6)
  { restKey: 'mumbai_street', name: 'Pav Bhaji', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: 'Bhaji + 2 Buttered Pav', tags: 'street food,snacks,popular', isTrending: true, description: 'Slow-mashed spiced vegetable bhaji topped with white butter, lime, onion, and toasted pav.', ingredients: 'Potatoes, cauliflower, green peas, tomatoes, pav bhaji masala, butter, toasted ladi pav', price: 169, imageUrl: 'dish_pav_bhaji', isVeg: true, prepMinutes: 16 },
  { restKey: 'mumbai_street', name: 'Vada Pav', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Spicy', portionInfo: '2 Pieces + Fried Chillies', tags: 'street food,snacks,popular', isTrending: true, description: 'Crispy spiced potato fritter tucked inside soft ladi pav with fiery dry garlic chutney.', ingredients: 'Spiced potato batata vada, gram flour batter, ladi pav, red garlic chutney, green chillies', price: 89, imageUrl: 'dish_vada_pav', isVeg: true, prepMinutes: 10 },
  { restKey: 'mumbai_street', name: 'Misal Pav', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Spicy', portionInfo: 'Misal + Farsan + 2 Pav', tags: 'street food,snacks,spicy', isTrending: false, description: 'Fiery sprouted moth bean curry topped with crunchy farsan, onion, coriander, and warm pav.', ingredients: 'Sprouted matki beans, goda masala, red chilli tarri, crunchy farsan, red onions, ladi pav', price: 149, imageUrl: '/images/dishes/misal-pav.jpg', isVeg: true, prepMinutes: 14 },
  { restKey: 'mumbai_street', name: 'Dabeli', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '2 Loaded Dabelis', tags: 'street food,snacks', isTrending: false, description: 'Kutchi spiced potato bun layered with sweet tamarind chutney, pomegranate, and roasted peanuts.', ingredients: 'Dabeli masala potato, buttered bun, tamarind-date chutney, pomegranate arils, masala peanuts', price: 99, imageUrl: '/images/dishes/dabeli.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'mumbai_street', name: 'Kanda Poha', category: 'Snacks', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Mild', portionInfo: 'Serves 1', tags: 'breakfast,snacks,healthy', isTrending: false, description: 'Fluffy flattened rice tossed with caramelized onion, peanuts, mustard seeds, and lime.', ingredients: 'Flattened rice flakes, sliced onions, roasted peanuts, mustard seeds, turmeric, fresh lime', price: 99, imageUrl: '/images/dishes/kanda-poha.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'mumbai_street', name: 'Masala Chai', category: 'Beverages', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Mild', portionInfo: '250 ml Flask', tags: 'beverages,drinks,popular', isTrending: false, description: 'Bold Assam tea simmered with crushed fresh ginger, green cardamom, and whole milk.', ingredients: 'Assam CTC tea leaves, whole milk, crushed ginger, green cardamom, cinnamon bark, sugar', price: 69, imageUrl: '/images/dishes/masala-chai.jpg', isVeg: true, prepMinutes: 6 },

  // Gujarat Thali House (4)
  { restKey: 'gujarat_thali', name: 'Gujarati Thali', category: 'Thalis', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Mild', portionInfo: 'Complete Meal for 1', tags: 'thali,signature,popular', isTrending: true, description: 'Khaman dhokla, sweet-tangy dal, shaak, kadhi, phulkas, jeera rice, papad, and shrikhand.', ingredients: 'Sweet-tangy dal, Gujarati kadhi, seasonal shaak, phulkas, jeera rice, dhokla, shrikhand', price: 299, imageUrl: '/images/dishes/gujarati-thali.jpg', isVeg: true, prepMinutes: 20 },
  { restKey: 'gujarat_thali', name: 'Khaman Dhokla', category: 'Snacks', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Mild', portionInfo: '6 Pieces + Green Chutney', tags: 'snacks,street food,healthy', isTrending: false, description: 'Steamed airy gram flour squares tempered with mustard seeds, curry leaves, and coconut.', ingredients: 'Steamed besan batter, mustard seeds, slit green chillies, curry leaves, grated coconut', price: 119, imageUrl: '/images/dishes/khaman-dhokla.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'gujarat_thali', name: 'Dal Baati Churma', category: 'Thalis', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '3 Baatis + Dal + Churma', tags: 'thali,traditional,popular', isTrending: true, description: 'Ghee-dipped baked wheat balls paired with five-lentil Rajasthani dal and sweet almond churma.', ingredients: 'Baked whole wheat baati, cow ghee, panchmel dal, jaggery wheat churma, almonds', price: 279, imageUrl: '/images/dishes/dal-baati-churma.jpg', isVeg: true, prepMinutes: 24 },
  { restKey: 'gujarat_thali', name: 'Puran Poli', category: 'Desserts', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Mild', portionInfo: '2 Warm Polis + Ghee', tags: 'desserts,sweets,traditional', isTrending: false, description: 'Paper-thin flatbreads filled with warm cardamom-jaggery chana dal paste brushed with ghee.', ingredients: 'Soft wheat dough, sweet chana dal puran, jaggery, nutmeg, cardamom, pure ghee', price: 159, imageUrl: '/images/dishes/puran-poli.jpg', isVeg: true, prepMinutes: 15 },

  // International (16)
  // Seoul Kitchen (4)
  { restKey: 'seoul_kitchen', name: 'Korean Fried Chicken', category: 'International', cuisine: 'Korean', cuisineOrigin: 'INTERNATIONAL', region: 'Korean', spiceLevel: 'Spicy', portionInfo: '6 Glazed Pieces', tags: 'international,popular,spicy', isTrending: true, description: 'Extra-crispy double-fried chicken glazed in sweet and fiery gochujang-garlic sauce.', ingredients: 'Double-fried chicken, gochujang glaze, honey, minced garlic, toasted white sesame, scallions', price: 369, imageUrl: 'dish_korean_fried_chicken', isVeg: false, prepMinutes: 22 },
  { restKey: 'seoul_kitchen', name: 'Tteokbokki', category: 'Snacks', cuisine: 'Korean', cuisineOrigin: 'INTERNATIONAL', region: 'Korean', spiceLevel: 'Spicy', portionInfo: 'Serves 1 Bowl', tags: 'international,street food,spicy', isTrending: false, description: 'Chewy rice cakes simmered in bold gochujang broth with toasted sesame and scallions.', ingredients: 'Cylindrical garaetteok rice cakes, gochujang paste, gochugaru, sesame oil, green onions', price: 269, imageUrl: '/images/dishes/tteokbokki.jpg', isVeg: true, prepMinutes: 16 },
  { restKey: 'seoul_kitchen', name: 'Bibimbap', category: 'Rice & Bowls', cuisine: 'Korean', cuisineOrigin: 'INTERNATIONAL', region: 'Korean', spiceLevel: 'Medium', portionInfo: 'Serves 1 Stone Bowl', tags: 'international,healthy', isTrending: false, description: 'Warm rice topped with seasoned spinach, carrots, mushrooms, kimchi, and a fried egg.', ingredients: 'Short-grain rice, spinach, carrots, shiitake mushrooms, bean sprouts, kimchi, fried egg', price: 329, imageUrl: 'dish_bibimbap', isVeg: false, prepMinutes: 20 },
  { restKey: 'seoul_kitchen', name: 'Korean Kimchi Fried Rice', category: 'Rice & Bowls', cuisine: 'Korean', cuisineOrigin: 'INTERNATIONAL', region: 'Korean', spiceLevel: 'Medium', portionInfo: 'Serves 1', tags: 'international,comfort', isTrending: false, description: 'Wok-tossed aged kimchi rice finished with sesame oil, nori ribbons, and soft egg.', ingredients: 'Aged napa kimchi, day-old steamed rice, sesame oil, soy sauce, nori seaweed, soft egg', price: 289, imageUrl: '/images/dishes/kimchi-fried-rice.jpg', isVeg: false, prepMinutes: 18 },

  // Tokyo Bowl (3)
  { restKey: 'tokyo_bowl', name: 'Sushi Platter', category: 'International', cuisine: 'Japanese', cuisineOrigin: 'INTERNATIONAL', region: 'Japanese', spiceLevel: 'Mild', portionInfo: '8 Assorted Pieces', tags: 'international,signature', isTrending: true, description: 'Chef-curated salmon nigiri and avocado-cucumber maki served with pickled ginger and wasabi.', ingredients: 'Seasoned sushi rice, Atlantic salmon, avocado, cucumber, nori, pickled ginger, wasabi', price: 449, imageUrl: '/images/dishes/sushi-platter.jpg', isVeg: false, prepMinutes: 22 },
  { restKey: 'tokyo_bowl', name: 'Tonkotsu Ramen', category: 'Noodles', cuisine: 'Japanese', cuisineOrigin: 'INTERNATIONAL', region: 'Japanese', spiceLevel: 'Mild', portionInfo: '550 ml Broth Bowl', tags: 'international,popular,comfort', isTrending: true, description: 'Rich slow-simmered broth with springy noodles, soft-boiled egg, charred corn, and scallions.', ingredients: 'Slow-simmered broth, alkaline ramen noodles, ajitsuke egg, sweet corn, nori, scallions', price: 389, imageUrl: 'dish_truffle_ramen', isVeg: false, prepMinutes: 24 },
  { restKey: 'tokyo_bowl', name: 'Japanese Katsu Curry', category: 'Rice & Bowls', cuisine: 'Japanese', cuisineOrigin: 'INTERNATIONAL', region: 'Japanese', spiceLevel: 'Mild', portionInfo: 'Serves 1', tags: 'international,comfort', isTrending: false, description: 'Golden panko cutlet paired with aromatic velvety Japanese curry over sticky short-grain rice.', ingredients: 'Panko-crusted chicken cutlet, Japanese roux curry, carrots, potatoes, short-grain rice', price: 359, imageUrl: '/images/dishes/japanese-katsu-curry.jpg', isVeg: false, prepMinutes: 22 },

  // Beijing Wok (3)
  { restKey: 'beijing_wok', name: 'Veg Hakka Noodles', category: 'Noodles', cuisine: 'Chinese', cuisineOrigin: 'INTERNATIONAL', region: 'Chinese', spiceLevel: 'Mild', portionInfo: 'Serves 1–2', tags: 'international,popular,snacks', isTrending: false, description: 'High-flame wok-tossed noodles with crisp bell peppers, cabbage, carrot, and light soy.', ingredients: 'Boiled wheat noodles, bell peppers, shredded cabbage, julienned carrots, light soy, garlic', price: 229, imageUrl: '/images/dishes/veg-hakka-noodles.jpg', isVeg: true, prepMinutes: 16 },
  { restKey: 'beijing_wok', name: 'Schezwan Fried Rice', category: 'Rice & Bowls', cuisine: 'Chinese', cuisineOrigin: 'INTERNATIONAL', region: 'Chinese', spiceLevel: 'Spicy', portionInfo: 'Serves 1–2', tags: 'international,spicy', isTrending: false, description: 'Fragrant long-grain rice tossed with fiery roasted red chilli schezwan sauce and scallions.', ingredients: 'Long-grain rice, fiery red chilli-garlic schezwan sauce, celery, beans, spring onions', price: 239, imageUrl: '/images/dishes/schezwan-fried-rice.jpg', isVeg: true, prepMinutes: 16 },
  { restKey: 'beijing_wok', name: 'Veg Manchurian', category: 'Snacks', cuisine: 'Chinese', cuisineOrigin: 'INTERNATIONAL', region: 'Chinese', spiceLevel: 'Medium', portionInfo: '8 Crispy Balls in Gravy', tags: 'international,snacks,popular', isTrending: false, description: 'Crisp vegetable dumplings coated in garlicky soy-ginger sauce with spring onion.', ingredients: 'Grated cabbage-carrot balls, dark soy sauce, minced ginger-garlic, green chillies, scallions', price: 219, imageUrl: '/images/dishes/veg-manchurian.jpg', isVeg: true, prepMinutes: 18 },

  // Little Italy (3)
  { restKey: 'little_italy', name: 'Margherita Pizza', category: 'Pizza', cuisine: 'Italian', cuisineOrigin: 'INTERNATIONAL', region: 'Italian', spiceLevel: 'Mild', portionInfo: '10-inch Sourdough', tags: 'international,popular', isTrending: false, description: 'Wood-fired sourdough base topped with San Marzano tomato sauce, mozzarella, and fresh basil.', ingredients: 'Sourdough pizza dough, San Marzano tomatoes, fior di latte mozzarella, fresh basil, olive oil', price: 349, imageUrl: 'dish_margherita_pizza', isVeg: true, prepMinutes: 20 },
  { restKey: 'little_italy', name: 'Alfredo Pasta', category: 'International', cuisine: 'Italian', cuisineOrigin: 'INTERNATIONAL', region: 'Italian', spiceLevel: 'Mild', portionInfo: 'Serves 1 + Garlic Bread', tags: 'international,comfort', isTrending: false, description: 'Silky fettuccine tossed in parmesan cream, roasted garlic, mushrooms, and cracked pepper.', ingredients: 'Fettuccine pasta, aged parmesan, heavy cream, button mushrooms, roasted garlic, parsley', price: 329, imageUrl: '/images/dishes/alfredo-pasta.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'little_italy', name: 'Classic Lasagna', category: 'International', cuisine: 'Italian', cuisineOrigin: 'INTERNATIONAL', region: 'Italian', spiceLevel: 'Mild', portionInfo: 'Baked Portion', tags: 'international,comfort', isTrending: false, description: 'Layered pasta sheets baked with slow tomato sauce, herb ricotta, and golden mozzarella.', ingredients: 'Fresh pasta sheets, slow-simmered tomato ragu, herb ricotta, mozzarella, oregano, basil', price: 379, imageUrl: '/images/dishes/classic-lasagna.jpg', isVeg: true, prepMinutes: 25 },

  // Mexican Fiesta (3)
  { restKey: 'mexican_fiesta', name: 'Street Tacos', category: 'International', cuisine: 'Mexican', cuisineOrigin: 'INTERNATIONAL', region: 'Mexican', spiceLevel: 'Medium', portionInfo: '3 Soft Corn Tacos', tags: 'international,snacks,popular', isTrending: false, description: 'Charred corn, black beans, pico de gallo, jalapeño salsa, and lime crema in warm tortillas.', ingredients: 'Soft corn tortillas, charred sweet corn, black beans, pico de gallo, jalapeño, lime crema', price: 279, imageUrl: '/images/dishes/street-tacos.jpg', isVeg: true, prepMinutes: 16 },
  { restKey: 'mexican_fiesta', name: 'Burrito Bowl', category: 'Rice & Bowls', cuisine: 'Mexican', cuisineOrigin: 'INTERNATIONAL', region: 'Mexican', spiceLevel: 'Medium', portionInfo: 'Serves 1 Loaded Bowl', tags: 'international,healthy', isTrending: false, description: 'Cilantro-lime rice stacked with seasoned beans, fajita peppers, corn salsa, and guacamole.', ingredients: 'Cilantro-lime rice, black beans, fajita bell peppers, roasted corn salsa, avocado guacamole', price: 319, imageUrl: '/images/dishes/burrito-bowl.jpg', isVeg: true, prepMinutes: 18 },
  { restKey: 'mexican_fiesta', name: 'Cheese Quesadilla', category: 'Snacks', cuisine: 'Mexican', cuisineOrigin: 'INTERNATIONAL', region: 'Mexican', spiceLevel: 'Mild', portionInfo: '4 Grilled Triangles', tags: 'international,snacks', isTrending: false, description: 'Griddled flour tortilla stuffed with melted cheddar, sweet corn, and smoky chipotle salsa.', ingredients: 'Flour tortilla, sharp cheddar blend, sweet corn, bell peppers, smoky chipotle salsa', price: 259, imageUrl: '/images/dishes/cheese-quesadilla.jpg', isVeg: true, prepMinutes: 14 },

  // Expanded Indian Street Food (16 new regional dishes -> 21 total Street Food items)
  // North Indian Street Food (5)
  { restKey: 'delhi_darbar', name: 'Pani Puri', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Spicy', portionInfo: '8 Puris + Mint Water', tags: 'street food,chaat,popular', isTrending: true, description: 'Crisp hollow semolina puris filled with spiced potato, chickpeas, and chilled mint-tamarind water.', ingredients: 'Semolina puris, boiled potato, black chickpeas, mint-coriander water, tamarind chutney, chaat masala', price: 59, imageUrl: '/images/dishes/pani-puri.jpg', isVeg: true, prepMinutes: 8 },
  { restKey: 'delhi_darbar', name: 'Aloo Tikki Chaat', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: '2 Crispy Tikkis + Curd', tags: 'street food,chaat,popular', isTrending: true, description: 'Crisp griddled potato patties smothered with spiced chickpea masala, chilled yogurt, and twin chutneys.', ingredients: 'Crisp potato tikkis, chana masala, whisked sweet curd, tamarind chutney, mint chutney, pomegranate', price: 89, imageUrl: '/images/dishes/aloo-tikki-chaat.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'punjab_dhaba', name: 'Chole Kulche', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: '2 Buttered Kulches + Chole', tags: 'street food,lunch,popular', isTrending: false, description: 'Tangy Delhi-style matar chole seasoned with roasted cumin and lime paired with soft toasted kulches.', ingredients: 'White dried peas, onion, tomato, ginger juliennes, roasted cumin, lime, soft kulcha bread', price: 129, imageUrl: '/images/dishes/chole-kulche.jpg', isVeg: true, prepMinutes: 14 },
  { restKey: 'delhi_darbar', name: 'Dahi Bhalla', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Mild', portionInfo: '2 Bhallas + Chilled Curd', tags: 'street food,chaat,cooling', isTrending: false, description: 'Soft soaked lentil dumplings drenched in creamy sweetened yogurt, saunth, and roasted cumin.', ingredients: 'Urad dal bhallas, thick sweet yogurt, tamarind-ginger saunth, mint chutney, cumin powder, sev', price: 99, imageUrl: '/images/dishes/dahi-bhalla.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'delhi_darbar', name: 'Ram Ladoo', category: 'Street Food', cuisine: 'North Indian', cuisineOrigin: 'INDIAN', region: 'North Indian', spiceLevel: 'Medium', portionInfo: '6 Fritters + Radish Slaw', tags: 'street food,snacks,winter', isTrending: false, description: 'Golden crisp moong-dal fritters topped with grated white radish, chaat masala, and fiery green chutney.', ingredients: 'Moong dal batter, chana dal, grated mooli radish, green coriander-chilli chutney, chaat masala', price: 79, imageUrl: '/images/dishes/ram-ladoo.jpg', isVeg: true, prepMinutes: 12 },

  // South Indian Street Food (4)
  { restKey: 'bangalore_darshini', name: 'Masala Puri', category: 'Street Food', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Spicy', portionInfo: '1 Loaded Chaat Plate', tags: 'street food,chaat,popular', isTrending: true, description: 'Crushed crisp puris drenched in hot aromatic green-pea gravy with raw onion, carrot, and crunchy sev.', ingredients: 'Crushed golgappa puris, spiced green peas gravy, chopped onions, grated carrot, coriander, sev', price: 79, imageUrl: '/images/dishes/masala-puri.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'hyderabad_biryani', name: 'Mirchi Bajji', category: 'Street Food', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Spicy', portionInfo: '4 Stuffed Bajjis', tags: 'street food,snacks,spicy', isTrending: false, description: 'Mild green chillies dipped in carom-spiced gram flour batter, fried golden, and stuffed with tangy onion.', ingredients: 'Long green chillies, besan gram flour, ajwain, chopped red onion, lemon juice, roasted peanut', price: 69, imageUrl: '/images/dishes/mirchi-bajji.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'chennai_tiffin', name: 'Punugulu', category: 'Street Food', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: '10 Crisp Bites + Chutney', tags: 'street food,snacks,popular', isTrending: false, description: 'Crunchy golden Andhra rice-lentil dumplings fried crisp outside and pillowy inside with ginger chutney.', ingredients: 'Fermented dosa batter, green chillies, cumin seeds, curry leaves, onion, red ginger chutney', price: 85, imageUrl: '/images/dishes/punugulu.jpg', isVeg: true, prepMinutes: 12 },
  { restKey: 'chennai_tiffin', name: 'Egg Bonda', category: 'Street Food', cuisine: 'South Indian', cuisineOrigin: 'INDIAN', region: 'South Indian', spiceLevel: 'Medium', portionInfo: '2 Halved Bondas + Chutney', tags: 'street food,snacks,non-veg', isTrending: false, description: 'Hard-boiled eggs coated in turmeric-chilli gram flour batter and served hot with spiced onion relish.', ingredients: 'Boiled eggs, spiced besan batter, turmeric, red chilli powder, curry leaves, onion-chilli topping', price: 99, imageUrl: '/images/dishes/egg-bonda.jpg', isVeg: false, prepMinutes: 12 },

  // West Indian Street Food (4)
  { restKey: 'mumbai_street', name: 'Sev Puri', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '6 Loaded Puris', tags: 'street food,chaat,popular', isTrending: true, description: 'Flat crisp papdis piled high with spiced potato, tomato, three chutneys, and a generous mound of nylon sev.', ingredients: 'Flat crisp puris, diced potato, raw onion, tomato, tamarind-garlic-mint chutneys, fine nylon sev', price: 89, imageUrl: '/images/dishes/sev-puri.jpg', isVeg: true, prepMinutes: 8 },
  { restKey: 'mumbai_street', name: 'Samosa Chaat', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '2 Crushed Samosas + Curd', tags: 'street food,chaat,popular', isTrending: false, description: 'Flaky spiced potato samosas crushed with hot chole, sweet tamarind glaze, cool curd, and crunchy sev.', ingredients: 'Spiced potato samosas, chickpea chole, sweet yogurt, tamarind chutney, mint chutney, sev', price: 79, imageUrl: '/images/dishes/samosa-chaat.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'gujarat_thali', name: 'Pyaaz Kachori', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '2 Flaky Kachoris + Chutney', tags: 'street food,breakfast,snacks', isTrending: false, description: 'Rajasthani golden flaky pastry stuffed with sweet-spicy caramelized fennel onion filling and chutneys.', ingredients: 'Flaky pastry shell, caramelized red onion, fennel seeds, hing, coriander seeds, tamarind chutney', price: 69, imageUrl: '/images/dishes/pyaaz-kachori.jpg', isVeg: true, prepMinutes: 10 },
  { restKey: 'mumbai_street', name: 'Bread Pakora', category: 'Street Food', cuisine: 'West Indian', cuisineOrigin: 'INDIAN', region: 'West Indian', spiceLevel: 'Medium', portionInfo: '2 Triangles + Green Chutney', tags: 'street food,breakfast,snacks', isTrending: false, description: 'White bread sandwiches filled with masala potato, dipped in crisp besan batter, and served piping hot.', ingredients: 'Sandwich bread, spiced potato filling, green chutney layer, ajwain gram flour batter', price: 75, imageUrl: '/images/dishes/bread-pakora.jpg', isVeg: true, prepMinutes: 12 },

  // East Indian Street Food (3)
  { restKey: 'kolkata_kitchen', name: 'Kolkata Puchka', category: 'Street Food', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Spicy', portionInfo: '8 Puchkas + Tetul Jol', tags: 'street food,chaat,popular', isTrending: true, description: 'Crisp wheat puchkas packed with tangy bhaja-masala potato mash and fiery tamarind-gondhoraj lime water.', ingredients: 'Atta wheat puchkas, mashed potato, kala chana, bhaja masala, tamarind water, gondhoraj lime', price: 69, imageUrl: '/images/dishes/kolkata-puchka.jpg', isVeg: true, prepMinutes: 8 },
  { restKey: 'kolkata_kitchen', name: 'Kolkata Kathi Roll', category: 'Street Food', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Medium', portionInfo: '1 Double-Egg Chicken Roll', tags: 'street food,popular,non-veg', isTrending: true, description: 'Flaky egg-washed paratha wrapped around smoky chargrilled chicken tikka, crisp onion, and green chilli.', ingredients: 'Egg-coated flaky paratha, marinated chicken tikka, sliced red onion, lime juice, green chilli, kasundi', price: 149, imageUrl: '/images/dishes/kolkata-kathi-roll.jpg', isVeg: false, prepMinutes: 15 },
  { restKey: 'kolkata_kitchen', name: 'Jhal Muri', category: 'Street Food', cuisine: 'East Indian', cuisineOrigin: 'INDIAN', region: 'East Indian', spiceLevel: 'Spicy', portionInfo: '1 Cone Bowl', tags: 'street food,snacks,light', isTrending: false, description: 'Crunchy puffed rice tossed with pungent mustard oil, roasted peanuts, chanachur, cucumber, and fresh lime.', ingredients: 'Puffed rice muri, mustard oil, chanachur mix, roasted peanuts, boiled potato, cucumber, green chilli', price: 59, imageUrl: '/images/dishes/jhal-muri.jpg', isVeg: true, prepMinutes: 6 },
];
