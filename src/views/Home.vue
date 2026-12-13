<template>
  <div>
    <img src="../assets/obra/Murs i camins/Paret del brugent al pont vell.jpg?format=webp&w=1600&quality=85" class="full-width-image" alt="Paret del Brugent al Pont Vell — pintura d'Isabel Boncompte" />
    <h1 class="page-title">Isabel Boncompte</h1>

    <div class="home-tiles">
      <router-link v-for="tile in tiles" :key="tile.to" :to="tile.to" class="home-tile">
        <img :src="tile.img" :alt="tile.label" />
        <span class="tile-label">{{ tile.label }}</span>
      </router-link>
    </div>
    <p class="all-work"><router-link to="/obra">{{ t('home.tota') }} →</router-link></p>

    <div class="row">
      <div class="column text-column">
        <h2 class="title is-2 has-text-centered">{{ t('home.quisoc') }}</h2>
        <p>{{ t('home.intro') }}</p>
        <p class="mt-4">{{ t('home.linies') }}</p>
        <p>{{ t('home.linia1') }}</p>
        <p>{{ t('home.linia2') }}</p>
      </div>
      <div class="column image-column">
        <img src="../assets/obra/Retrats/Moment.jpg?format=webp&w=1200&quality=85" class="full-width-image" alt="Moment — retrat a l'oli d'Isabel Boncompte" />
      </div>
    </div>
  </div>
</template>

<script>
import { t, locale } from '../i18n.js'
import { series } from '../series.js'
import retrats from "../assets/obra/Retrats/Maria a l'hivern.jpg?format=webp&w=900&quality=80"
import murs from '../assets/obra/Murs i camins/Marge de pedra seca.jpg?format=webp&w=900&quality=80'
import botanica from '../assets/obra/Botànica/Roure reboll.jpg?format=webp&w=900&quality=80'
import ceramica from '../assets/obra/Botiga/Bol Turquesa.jpg?format=webp&w=900&quality=80'

export default {
  computed: {
    locale() {
      return locale.value
    },
    tiles() {
      return [
        { to: '/obra/retratsifigura', label: series.retratsifigura.title, img: retrats },
        { to: '/obra/mursicamins', label: series.mursicamins.title, img: murs },
        { to: '/obra/botanica', label: series.botanica.title, img: botanica },
        { to: '/ceramica', label: t('shop.title'), img: ceramica },
      ]
    },
  },
  methods: { t },
};
</script>

<style scoped>
.home-tiles {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 1.5rem;
}

.home-tile {
  display: block;
  padding: 0;
}

.home-tile img {
  display: block;
  width: 100%;
  aspect-ratio: 4 / 5;
  object-fit: cover;
  transition: opacity 0.2s ease-in-out;
}

.home-tile:hover {
  background-color: transparent;
}

.home-tile:hover img {
  opacity: 0.85;
}

.tile-label {
  display: block;
  margin-top: 0.7rem;
  font-size: 0.8rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  text-align: center;
  color: var(--color-ink);
}

.all-work {
  margin: 1.75rem 0 4rem;
  text-align: center;
  font-size: 0.9rem;
  letter-spacing: 0.06em;
}

.row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}

.column {
  flex-basis: 50%;
}

.image-column {
  order: 2;
}

.image-column img {
  max-height: 56vh;
  width: auto;
  margin: 0 auto;
  display: block;
}

.text-column {
  order: 1;
  justify-content: center;
  align-items: center;
  text-align: center;
  height: 100%;
}

.text-column p {
  margin: 0;
}

/* Switch to single-column layout on smaller screens */
@media (max-width: 768px) {
  .home-tiles {
    grid-template-columns: repeat(2, 1fr);
    gap: 1rem;
  }
  .column {
    flex-basis: 100%;
  }
  .image-column, .text-column {
    margin: 20px 0;
  }
  .image-column {
    order: 2;
  }
  .text-column {
    order: 1;
  }
}
</style>