import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'SimilarityAnalysis',
    component: () => import('@/views/SimilarityAnalysisView.vue')
  },
  {
    path: '/similarity',
    name: 'SimilarityAnalysisAlias',
    component: () => import('@/views/SimilarityAnalysisView.vue')
  },
  {
    path: '/product-management',
    name: 'ProductManagement',
    component: () => import('@/views/ProductManagementView.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router

