<template>
  <div>
    <h1 class="page-title">{{ t('nav.obra') }}</h1>
    <div class="series-grid">
      <router-link v-for="item in items" :key="item.to" :to="item.to" class="series-tile">
        <img :src="item.cover" :alt="item.label" loading="lazy" />
        <span class="series-label">{{ item.label }}</span>
      </router-link>
    </div>
  </div>
</template>

<script>
import { series } from '../series.js'
import { t, locale } from '../i18n.js'

const data = import.meta.glob('../assets/obra/*.json', { eager: true, import: 'default' })
const optimized = import.meta.glob('../assets/obra/**/*.jpg', {
  eager: true,
  import: 'default',
  query: { format: 'webp', w: 900, quality: 80 }
})

export default {
  computed: {
    locale() {
      return locale.value
    },
    items() {
      return Object.entries(series)
        .filter(([, s]) => s.inMenu)
        .map(([slug, s]) => ({
          to: `/obra/${slug}`,
          label: s.title,
          cover: optimized[`..${s.cover ?? data[`../assets/obra/${s.json}.json`][0].image}`],
        }))
    },
  },
  methods: { t },
}
</script>

<style scoped>
.series-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2rem 1.5rem;
  margin-bottom: 3rem;
}

.series-tile {
  display: block;
  padding: 0;
}

.series-tile img {
  display: block;
  width: 100%;
  aspect-ratio: 1 / 1;
  object-fit: contain;
  object-position: center bottom;
  transition: opacity 0.2s ease-in-out;
}

.series-label {
  display: block;
  margin-top: 0.7rem;
  font-size: 0.8rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-align: center;
  color: var(--color-ink);
}

.series-tile:hover {
  background-color: transparent;
}

.series-tile:hover img {
  opacity: 0.85;
}

.series-tile:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 3px;
}

@media (max-width: 1100px) {
  .series-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 768px) {
  .series-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 1.5rem 1rem;
  }
}
</style>
