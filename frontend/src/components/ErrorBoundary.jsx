import { Component } from 'react'

// If one page crashes, show the error instead of a blank white screen;
// the menu keeps working so the user can go to another page.
export default class ErrorBoundary extends Component {
  state = { error: null }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidUpdate(prev) {
    if (prev.resetKey !== this.props.resetKey && this.state.error) this.setState({ error: null })
  }

  render() {
    if (this.state.error) {
      return (
        <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
          <p className="font-semibold">This page crashed.</p>
          <p className="mt-1 font-mono text-xs">{String(this.state.error.message || this.state.error)}</p>
          <p className="mt-3 text-red-600">Open another page from the menu, or reload the browser. Details are in the browser console (F12).</p>
        </div>
      )
    }
    return this.props.children
  }
}
