import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Dashboard from './views/Dashboard.vue'
import Products from './views/Products.vue'
import Generate from './views/Generate.vue'
import Launch from './views/Launch.vue'
import Studio from './views/Studio.vue'
import BrandEdit from './views/BrandEdit.vue'
import './style.css'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/',                           component: Dashboard  },
    { path: '/brands/:brandId',            component: BrandEdit  },
    { path: '/brands/:brandId/products',   component: Products   },
    { path: '/generate',                   component: Generate   },
    { path: '/launch',                     component: Launch     },
    { path: '/studio',                     component: Studio     },
  ],
})

const pinia = createPinia()
const app = createApp(App)
app.use(pinia)
app.use(router)
app.mount('#app')
