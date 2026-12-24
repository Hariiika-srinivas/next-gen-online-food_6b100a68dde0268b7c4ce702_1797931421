/**
 * Portable, production-safe food image registry.
 *
 * All original studio photographs live in `public/images/studio/` (originals also
 * preserved in `src/assets/images/`). Serving them from `public/` avoids Vite
 * `/@fs/C:/...` realpath leaks on Windows SUBST drives (e.g. `R:\frontend`) and
 * directories containing spaces or special characters like `&`.
 */

const NORMALIZED_BASE = (() => {
  const raw = (import.meta.env.BASE_URL || '/').trim();
  return raw.endsWith('/') ? raw : `${raw}/`;
})();

function studioImageUrl(filename: string): string {
  return `${NORMALIZED_BASE}images/studio/${filename}`;
}

export const HERO_IMAGE = studioImageUrl('hero_indian_spread_1798028389934.jpg');

export const IMAGE_BY_KEY: Record<string, string> = {
  hero_indian_spread: studioImageUrl('hero_indian_spread_1798028389934.jpg'),
  dish_masala_dosa: studioImageUrl('dish_masala_dosa_1798028390416.jpg'),
  dish_idli_sambar: studioImageUrl('dish_idli_sambar_1798029265300.jpg'),
  dish_punjabi_thali: studioImageUrl('dish_punjabi_thali_1798028390186.jpg'),
  dish_butter_chicken: studioImageUrl('dish_butter_chicken_1798029264023.jpg'),
  dish_dal_makhani: studioImageUrl('dish_dal_makhani_1798029263777.jpg'),
  dish_pav_bhaji: studioImageUrl('dish_pav_bhaji_1798028390455.jpg'),
  dish_vada_pav: studioImageUrl('dish_vada_pav_1798029266234.jpg'),
  dish_bengali_fish_curry: studioImageUrl('dish_bengali_fish_curry_1798028389817.jpg'),
  dish_kolkata_biryani: studioImageUrl('dish_kolkata_biryani_1798029265953.jpg'),
  dish_hyderabadi_biryani: studioImageUrl('dish_hyderabadi_biryani_1798026952227.jpg'),
  dish_paneer_tikka: studioImageUrl('dish_paneer_tikka_1798026537424.jpg'),
  dish_korean_fried_chicken: studioImageUrl('dish_korean_fried_chicken_1798028390347.jpg'),
  dish_bibimbap: studioImageUrl('dish_bibimbap_1798029265876.jpg'),
  dish_truffle_ramen: studioImageUrl('dish_truffle_ramen_1798026537147.jpg'),
  dish_margherita_pizza: studioImageUrl('dish_margherita_pizza_1798026535850.jpg'),
  hero_artisan_table: studioImageUrl('hero_artisan_table_1798026535056.jpg'),
  dish_salmon_bowl: studioImageUrl('dish_salmon_bowl_1798026537311.jpg'),
  dish_matcha_tiramisu: studioImageUrl('dish_matcha_tiramisu_1798026536707.jpg'),
  dish_brioche_burger: studioImageUrl('dish_brioche_burger_1798026951072.jpg'),
  dish_mezze_platter: studioImageUrl('dish_mezze_platter_1798026948402.jpg'),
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

/** Return a portable photo URL only when a genuinely mapped or valid URL exists;
 *  otherwise null so UI renders a clean regional fallback card. */
export function resolveOptionalFoodImage(keyOrUrl?: string | null): string | null {
  if (!keyOrUrl || !keyOrUrl.trim()) return null;
  const trimmed = keyOrUrl.trim();
  if (trimmed.includes('/@fs/') || /^[a-zA-Z]:[\\/]/.test(trimmed)) return null;
  if (IMAGE_BY_KEY[trimmed]) return IMAGE_BY_KEY[trimmed];
  if (trimmed.startsWith('/images/')) {
    return `${NORMALIZED_BASE}${trimmed.slice(1)}`;
  }
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return null;
}

export function resolveFoodImage(keyOrUrl?: string | null): string {
  return resolveOptionalFoodImage(keyOrUrl) || HERO_IMAGE;
}
