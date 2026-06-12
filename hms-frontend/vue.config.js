const { defineConfig } = require('@vue/cli-service')
const path = require('path')

module.exports = defineConfig({
  transpileDependencies: true,
  chainWebpack: config => {
    config.plugin('copy').tap(options => {
      // Robustly ignore index.html for CopyPlugin on Windows
      options[0].patterns[0].globOptions.ignore.push('**/index.html')
      return options
    })
  }
})
