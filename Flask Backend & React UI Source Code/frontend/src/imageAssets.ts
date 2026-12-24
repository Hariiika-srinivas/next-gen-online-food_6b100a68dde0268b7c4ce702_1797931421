import heroIndianSpread from './assets/images/hero_indian_spread_1798028389934.jpg';
import dishMasalaDosa from './assets/images/dish_masala_dosa_1798028390416.jpg';
import dishPunjabiThali from './assets/images/dish_punjabi_thali_1798028390186.jpg';
import dishPavBhaji from './assets/images/dish_pav_bhaji_1798028390455.jpg';
import dishBengaliFishCurry from './assets/images/dish_bengali_fish_curry_1798028389817.jpg';
import dishKoreanFriedChicken from './assets/images/dish_korean_fried_chicken_1798028390347.jpg';
import dishButterChicken from './assets/images/dish_butter_chicken_1798029264023.jpg';
import dishDalMakhani from './assets/images/dish_dal_makhani_1798029263777.jpg';
import dishIdliSambar from './assets/images/dish_idli_sambar_1798029265300.jpg';
import dishVadaPav from './assets/images/dish_vada_pav_1798029266234.jpg';
import dishBibimbap from './assets/images/dish_bibimbap_1798029265876.jpg';
import dishKolkataBiryani from './assets/images/dish_kolkata_biryani_1798029265953.jpg';

import heroArtisanTable from './assets/images/hero_artisan_table_1798026535056.jpg';
import dishMargheritaPizza from './assets/images/dish_margherita_pizza_1798026535850.jpg';
import dishSalmonBowl from './assets/images/dish_salmon_bowl_1798026537311.jpg';
import dishTruffleRamen from './assets/images/dish_truffle_ramen_1798026537147.jpg';
import dishPaneerTikka from './assets/images/dish_paneer_tikka_1798026537424.jpg';
import dishMatchaTiramisu from './assets/images/dish_matcha_tiramisu_1798026536707.jpg';
import dishBriocheBurger from './assets/images/dish_brioche_burger_1798026951072.jpg';
import dishMezzePlatter from './assets/images/dish_mezze_platter_1798026948402.jpg';
import dishHyderabadiBiryani from './assets/images/dish_hyderabadi_biryani_1798026952227.jpg';

export const HERO_IMAGE = heroIndianSpread;

export const IMAGE_BY_KEY: Record<string, string> = {
  hero_indian_spread: heroIndianSpread,
  dish_masala_dosa: dishMasalaDosa,
  dish_idli_sambar: dishIdliSambar,
  dish_punjabi_thali: dishPunjabiThali,
  dish_butter_chicken: dishButterChicken,
  dish_dal_makhani: dishDalMakhani,
  dish_pav_bhaji: dishPavBhaji,
  dish_vada_pav: dishVadaPav,
  dish_bengali_fish_curry: dishBengaliFishCurry,
  dish_kolkata_biryani: dishKolkataBiryani,
  dish_hyderabadi_biryani: dishHyderabadiBiryani,
  dish_paneer_tikka: dishPaneerTikka,
  dish_korean_fried_chicken: dishKoreanFriedChicken,
  dish_bibimbap: dishBibimbap,
  dish_truffle_ramen: dishTruffleRamen,
  dish_margherita_pizza: dishMargheritaPizza,
  hero_artisan_table: heroArtisanTable,
  dish_salmon_bowl: dishSalmonBowl,
  dish_matcha_tiramisu: dishMatchaTiramisu,
  dish_brioche_burger: dishBriocheBurger,
  dish_mezze_platter: dishMezzePlatter,
};

export const IMAGE_PRESET_OPTIONS: Array<{ key: string; label: string }> = [
  { key: '', label: 'None (Use Regional Card Fallback)' },
  { key: 'dish_butter_chicken', label: 'Butter Chicken Photo' },
  { key: 'dish_dal_makhani', label: 'Dal Makhani Photo' },
  { key: 'dish_paneer_tikka', label: 'Paneer Butter Masala Photo' },
  { key: 'dish_punjabi_thali', label: 'Punjabi Thali Photo' },
  { key: 'dish_masala_dosa', label: 'Masala Dosa Photo' },
  { key: 'dish_idli_sambar', label: 'Idli Sambar Photo' },
  { key: 'dish_hyderabadi_biryani', label: 'Hyderabadi Biryani Photo' },
  { key: 'dish_kolkata_biryani', label: 'Kolkata Biryani Photo' },
  { key: 'dish_bengali_fish_curry', label: 'Bengali Fish Curry Photo' },
  { key: 'dish_pav_bhaji', label: 'Pav Bhaji Photo' },
  { key: 'dish_vada_pav', label: 'Vada Pav Photo' },
  { key: 'dish_korean_fried_chicken', label: 'Korean Fried Chicken Photo' },
  { key: 'dish_bibimbap', label: 'Bibimbap Photo' },
  { key: 'dish_truffle_ramen', label: 'Tonkotsu Ramen Photo' },
  { key: 'dish_margherita_pizza', label: 'Margherita Pizza Photo' },
];

/** Return a photo or local dish illustration URL only when a genuinely matching
 *  image exists; otherwise null so UI renders a clean regional fallback card. */
export function resolveOptionalFoodImage(keyOrUrl?: string | null): string | null {
  if (!keyOrUrl || !keyOrUrl.trim()) return null;
  const trimmed = keyOrUrl.trim();
  if (IMAGE_BY_KEY[trimmed]) return IMAGE_BY_KEY[trimmed];
  if (trimmed.startsWith('/images/')) return trimmed;
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return null;
}

export function resolveFoodImage(keyOrUrl?: string | null): string {
  return resolveOptionalFoodImage(keyOrUrl) || heroIndianSpread;
}
