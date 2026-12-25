import { useEffect, useState } from 'react'
import { createNote, deleteNote, getNotes, PAGE_SIZE, updateNote } from './api'

const emptyForm = { title: '', content: '' }

export default function Notes({ onLogout }) {
  const [notes, setNotes] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null) // null = creating a new note
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [hasMore, setHasMore] = useState(false)

  function handleError(err) {
    if (err.status === 401) onLogout() // token expired
    else setError(err.message)
  }

  // READ (first page)
  useEffect(() => {
    getNotes()
      .then((page) => {
        setNotes(page)
        setHasMore(page.length === PAGE_SIZE)
      })
      .catch(handleError)
      .finally(() => setLoading(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // READ (next page: notes older than the last one shown)
  async function loadMore() {
    setError('')
    setLoading(true)
    try {
      const page = await getNotes(notes.at(-1)?.id)
      setNotes((prev) => [...prev, ...page])
      setHasMore(page.length === PAGE_SIZE)
    } catch (err) {
      handleError(err)
    } finally {
      setLoading(false)
    }
  }

  function resetForm() {
    setForm(emptyForm)
    setEditingId(null)
  }

  // CREATE or UPDATE
  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    try {
      if (editingId === null) {
        const created = await createNote(form)
        setNotes((prev) => [created, ...prev]) // newest first
      } else {
        const updated = await updateNote(editingId, form)
        setNotes((prev) => prev.map((n) => (n.id === updated.id ? updated : n)))
      }
      resetForm()
    } catch (err) {
      handleError(err)
    }
  }

  function startEdit(note) {
    setEditingId(note.id)
    setForm({ title: note.title, content: note.content })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  // DELETE
  async function handleDelete(note) {
    if (!window.confirm(`Delete "${note.title}"?`)) return
    setError('')
    try {
      await deleteNote(note.id)
      setNotes((prev) => prev.filter((n) => n.id !== note.id))
      if (editingId === note.id) resetForm()
    } catch (err) {
      handleError(err)
    }
  }

  return (
    <>
      <header>
        <h1>My notes</h1>
        <button className="secondary" onClick={onLogout}>Log out</button>
      </header>

      <form className="card" onSubmit={handleSubmit}>
        <input
          placeholder="Title"
          aria-label="Title"
          maxLength={100}
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
          required
        />
        <textarea
          placeholder="Write something..."
          aria-label="Content"
          rows={4}
          value={form.content}
          onChange={(e) => setForm({ ...form, content: e.target.value })}
        />
        <div className="actions">
          <button>{editingId === null ? 'Add note' : 'Save changes'}</button>
          {editingId !== null && (
            <button type="button" className="secondary" onClick={resetForm}>Cancel</button>
          )}
        </div>
      </form>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p>Loading...</p>}
      {!loading && !error && notes.length === 0 && <p>No notes yet. Add your first one above.</p>}

      <div className="grid">
        {notes.map((note) => (
          <article className="card" key={note.id}>
            <h2>{note.title}</h2>
            <p className="content">{note.content}</p>
            <div className="actions">
              <button className="secondary" onClick={() => startEdit(note)}>Edit</button>
              <button className="danger" onClick={() => handleDelete(note)}>Delete</button>
            </div>
          </article>
        ))}
      </div>

      {hasMore && (
        <button className="secondary load-more" onClick={loadMore} disabled={loading}>
          Load more
        </button>
      )}
    </>
  )
}