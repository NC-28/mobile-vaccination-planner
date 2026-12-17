// simple stand-ins for what jsdom doesn't have. set on the objects themselves, since many tests take
// vi.stubGlobal away again

HTMLDialogElement.prototype.showModal = function showModal() {
  this.open = true
  const onKey = (event) => {
    if (!this.isConnected || !this.open) {
      document.removeEventListener('keydown', onKey)
    } else if (event.key === 'Escape' && this.dispatchEvent(new Event('cancel', { cancelable: true }))) {
      this.close()
    }
  }
  document.addEventListener('keydown', onKey)
}

HTMLDialogElement.prototype.close = function close() {
  if (this.open) {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
}

window.matchMedia = (media) => ({ media, matches: false, addEventListener() {}, removeEventListener() {} })
window.scrollTo = () => {}
Element.prototype.scrollIntoView = () => {}
