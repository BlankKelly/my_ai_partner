import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { skillApi } from '../services/api'

export function SkillManagerPage() {
  const [importUrl, setImportUrl] = useState('')
  const [localName, setLocalName] = useState('')
  const [localContent, setLocalContent] = useState('')
  const [error, setError] = useState('')
  const [searchTerm, setSearchTerm] = useState('')
  const [category, setCategory] = useState('all')
  const queryClient = useQueryClient()

  const { data: skills = [], isLoading } = useQuery({
    queryKey: ['skills'],
    queryFn: skillApi.getSkills
  })

  const importMutation = useMutation({
    mutationFn: () => skillApi.importSkill(importUrl),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['skills'] })
      setImportUrl('')
      setError('')
    },
    onError: (err: Error) => setError(err.message)
  })

  const addLocalMutation = useMutation({
    mutationFn: () => skillApi.addLocalSkill(localName, localContent),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['skills'] })
      setLocalName('')
      setLocalContent('')
      setError('')
    },
    onError: (err: Error) => setError(err.message)
  })

  const deleteMutation = useMutation({
    mutationFn: skillApi.deleteSkill,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['skills'] })
    }
  })

  const handleImport = (e: React.FormEvent) => {
    e.preventDefault()
    if (!importUrl.trim()) return
    importMutation.mutate()
  }

  const handleAddLocal = (e: React.FormEvent) => {
    e.preventDefault()
    if (!localName.trim() || !localContent.trim()) return
    addLocalMutation.mutate()
  }

  const getSkillCategory = (skill: any) => {
    const description = skill.description.toLowerCase()
    if (description.includes('diagram') || description.includes('chart')) {
      return 'diagram'
    } else if (description.includes('code') || description.includes('program')) {
      return 'code'
    } else if (description.includes('text') || description.includes('write')) {
      return 'text'
    } else {
      return 'other'
    }
  }

  const filteredSkills = skills.filter((skill: any) => {
    const matchesSearch = skill.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                        skill.description.toLowerCase().includes(searchTerm.toLowerCase())
    const matchesCategory = category === 'all' || getSkillCategory(skill) === category
    return matchesSearch && matchesCategory
  })

  return (
    <div className="skill-manager">
      <header className="skill-header">
        <h1>Skill Manager</h1>
      </header>

      <section className="skill-section">
        <h2>Import from URL</h2>
        <form onSubmit={handleImport}>
          <input
            type="url"
            value={importUrl}
            onChange={(e) => setImportUrl(e.target.value)}
            placeholder="https://example.com/SKILL.md"
          />
          <button type="submit" disabled={importMutation.isPending}>
            {importMutation.isPending ? 'Importing...' : 'Import'}
          </button>
        </form>
      </section>

      <section className="skill-section">
        <h2>Add Local Skill</h2>
        <form onSubmit={handleAddLocal}>
          <input
            type="text"
            value={localName}
            onChange={(e) => setLocalName(e.target.value)}
            placeholder="Skill name"
          />
          <textarea
            value={localContent}
            onChange={(e) => setLocalContent(e.target.value)}
            placeholder="Paste SKILL.md content here..."
            rows={10}
          />
          <button type="submit" disabled={addLocalMutation.isPending}>
            {addLocalMutation.isPending ? 'Adding...' : 'Add Skill'}
          </button>
        </form>
      </section>

      <section className="skill-section">
        <div className="skill-filter">
          <h2>Installed Skills</h2>
          <div className="filter-controls">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search skills..."
              className="skill-search"
            />
            <select 
              value={category} 
              onChange={(e) => setCategory(e.target.value)}
              className="skill-category"
            >
              <option value="all">All Categories</option>
              <option value="diagram">Diagrams</option>
              <option value="code">Code</option>
              <option value="text">Text</option>
              <option value="other">Other</option>
            </select>
          </div>
        </div>
        
        {isLoading ? (
          <p>Loading...</p>
        ) : filteredSkills.length === 0 ? (
          <p>No skills found.</p>
        ) : (
          <ul className="skill-list">
            {filteredSkills.map((skill: any) => (
              <li key={skill.name} className="skill-item">
                <div className="skill-info">
                  <div className="skill-header-info">
                    <strong>{skill.name}</strong>
                    <span className={`skill-category-badge ${getSkillCategory(skill)}`}>
                      {getSkillCategory(skill).charAt(0).toUpperCase() + getSkillCategory(skill).slice(1)}
                    </span>
                  </div>
                  <p>{skill.description}</p>
                </div>
                <button
                  onClick={() => deleteMutation.mutate(skill.name)}
                  disabled={deleteMutation.isPending}
                >
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      {error && <div className="error-message">{error}</div>}
    </div>
  )
}
