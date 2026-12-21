import { useEffect, useState } from 'react';
import { BriefcaseBusiness, FileText, LayoutDashboard, Settings, Users, Plus, Upload, Search, Bell, ArrowUpRight } from 'lucide-react';

const API = 'http://localhost:8000/api';
type Profile = { id: string; name: string; active: boolean; criteria: Record<string, unknown> };
type Resume = { id: string; name: string; size_bytes: number; archived: boolean; created_at: string };
type Job = { id: string; title: string; company: string; location: string; description: string; source_url: string; status: string; match_score: number; score_breakdown: { matching_skills?: string[]; missing_skills?: string[]; hard_constraint_failures?: string[] }; notes: string };

export default function App() {
  const [page, setPage] = useState('Overview');
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [message, setMessage] = useState('');
  const [importReport, setImportReport] = useState('');
  const refresh = async () => {
    try {
      const [p, r, j] = await Promise.all([fetch(`${API}/profiles`), fetch(`${API}/resumes`), fetch(`${API}/jobs`)]);
      if (p.ok) setProfiles(await p.json());
      if (r.ok) setResumes(await r.json());
      if (j.ok) setJobs(await j.json());
      setMessage('');
    } catch { setMessage('API is unavailable. Start the FastAPI server to load your workspace.'); }
  };
  useEffect(() => { void refresh(); }, []);
  const addProfile = async () => {
    const name = window.prompt('Name this search profile');
    if (!name?.trim()) return;
    const titles = window.prompt('Target job titles (comma separated)') ?? '';
    const required = window.prompt('Must-have job skills (comma separated)') ?? '';
    const locations = window.prompt('Target locations (comma separated)') ?? '';
    const list = (value: string) => value.split(',').map(item => item.trim()).filter(Boolean);
    const response = await fetch(`${API}/profiles`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, criteria: { target_titles: list(titles), required_skills: list(required), locations: list(locations) }, active: profiles.length === 0 }) });
    if (response.ok) void refresh(); else setMessage('Could not save the profile.');
  };
  const upload = async (file?: File) => {
    if (!file) return;
    const body = new FormData(); body.append('file', file);
    const response = await fetch(`${API}/resumes`, { method: 'POST', body });
    if (response.ok) void refresh(); else setMessage((await response.json()).detail ?? 'Upload failed.');
  };
  const activateProfile = async (profile: Profile) => {
    const response = await fetch(`${API}/profiles/${profile.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ active: !profile.active }) });
    if (response.ok) void refresh(); else setMessage('Could not update the search profile.');
  };
  const archiveResume = async (resume: Resume) => {
    const response = await fetch(`${API}/resumes/${resume.id}?archived=true`, { method: 'PATCH' });
    if (response.ok) void refresh(); else setMessage('Could not archive the resume.');
  };
  const addJob = async () => {
    const title = window.prompt('Job title'); if (!title?.trim()) return;
    const company = window.prompt('Company name'); if (!company?.trim()) return;
    const description = window.prompt('Paste the job description (at least 20 characters)'); if (!description || description.trim().length < 20) return;
    const location = window.prompt('Location (optional)') ?? '';
    const source_url = window.prompt('Job URL (optional)') ?? '';
    const response = await fetch(`${API}/jobs`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title, company, description, location, source_url }) });
    if (response.ok) void refresh(); else setMessage((await response.json()).detail ?? 'Could not add this job.');
  };
  const reviewJob = async (job: Job, status: string) => {
    const response = await fetch(`${API}/jobs/${job.id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) });
    if (response.ok) void refresh(); else setMessage('Could not update the job.');
  };
  const importCsv = async (file?: File) => {
    if (!file) return;
    const body = new FormData(); body.append('file', file);
    const response = await fetch(`${API}/jobs/import-csv`, { method: 'POST', body });
    const result = await response.json();
    if (response.ok) { setImportReport(`Imported ${result.imported}; skipped ${result.duplicates} duplicates; ${result.invalid} invalid rows.`); void refresh(); }
    else setMessage(result.detail ?? 'CSV import failed.');
  };
  const nav = [ ['Overview', LayoutDashboard], ['Job Search', Search], ['Applications', BriefcaseBusiness], ['Resumes', FileText], ['Networking', Users], ['Settings', Settings] ] as const;
  return <div className="shell">
    <aside className="sidebar"><div className="brand"><div className="brand-mark">C</div><span>CareerPilot <b>AI</b></span></div><div className="workspace-label">WORKSPACE</div><nav>{nav.map(([label, Icon]) => { const ready = ['Overview', 'Job Search', 'Resumes'].includes(label); return <button key={label} disabled={!ready} title={ready ? label : 'Planned for a later phase'} className={`nav-item ${page === label ? 'selected' : ''}`} onClick={() => setPage(label)}><Icon size={18}/>{label}{label === 'Job Search' && <span className="nav-count">{profiles.length}</span>}</button>; })}</nav><div className="sidebar-bottom"><div className="avatar">CP</div><div><strong>My workspace</strong><small>Personal account</small></div><span className="dots">•••</span></div></aside>
    <main className="main"><header><div className="crumb">Workspace <span>/</span> {page}</div><div className="header-actions"><button className="icon-button" aria-label="Notifications"><Bell size={18}/></button><div className="mini-avatar">CP</div></div></header>
      <section className="content"><div className="welcome-row"><div><div className="eyebrow">CAREER WORKSPACE</div><h1>{page === 'Overview' ? 'Good morning. Let’s make progress.' : page}</h1><p className="subhead">Your career search, preparation, and next steps in one place.</p></div><button className="primary" onClick={() => setPage('Job Search')}><Plus size={17}/> Start a search</button></div>
      {message && <div className="notice">{message}</div>}
      <div className="stats-grid">{[['Search profiles', profiles.length, 'Manage your target roles'],['Jobs reviewed', jobs.length, 'Manual imports and matches'],['Applications', '—', 'Application tracking comes next'],['Interviews', '—', 'Preparation comes next']].map(([label,value,caption])=><div className="stat-card" key={label}><div className="stat-label">{label}<ArrowUpRight size={15}/></div><div className="stat-value">{value}</div><div className="stat-caption">{caption}</div></div>)}</div>
      {page === 'Job Search' && <div className="section-heading"><div><h2>Job review</h2><p>Import job descriptions from CSV or add one manually. Required CSV columns: Job Title, Company, Description; Location and Job URL are optional.</p></div><div className="job-actions"><a className="text-button" href="/jobs_import_template.csv" download>Download template</a><label className="text-button file-action"><Upload size={15}/> Import CSV<input type="file" accept=".csv,text/csv" onChange={e => void importCsv(e.target.files?.[0])}/></label><button className="text-button" onClick={() => void addJob()}><Plus size={15}/> Add manually</button></div></div>}
      {page === 'Job Search' && importReport && <div className="import-report">{importReport}</div>}
      {page === 'Job Search' && <div className="job-list">{jobs.length ? jobs.map(job => <article className="job-card" key={job.id}><div className="job-top"><div><h3>{job.title}</h3><p>{job.company}{job.location ? ` · ${job.location}` : ''}</p></div><div className="score"><strong>{job.match_score}</strong><span>MATCH</span></div></div><div className="job-summary">{job.description.slice(0, 260)}{job.description.length > 260 ? '…' : ''}</div><div className="job-tags">{job.score_breakdown.matching_skills?.slice(0, 5).map(skill => <span className="tag" key={skill}>{skill}</span>)}{job.score_breakdown.hard_constraint_failures?.map(reason => <span className="tag warning-tag" key={reason}>{reason}</span>)}</div><div className="job-bottom"><span className={`status-pill ${job.status}`}>{job.status}</span>{job.source_url && <a href={job.source_url} target="_blank" rel="noreferrer">Open source</a>}<div className="job-actions"><button className="text-button" onClick={() => void reviewJob(job, 'rejected')}>Reject</button><button className="approve-button" onClick={() => void reviewJob(job, 'approved')}>Approve</button></div></div></article>) : <div className="activity-card empty"><div><strong>No jobs in your review queue</strong><p>Import a CSV that includes each job description to have CareerPilot score it.</p></div></div>}</div>}
      {page === 'Job Search' && <div className="section-heading"><div><h2>Search profiles</h2><p>Set up target roles; profile criteria can be expanded in Settings.</p></div><button className="text-button" onClick={addProfile}><Plus size={15}/> New profile</button></div>}
      {page === 'Job Search' && <div className="activity-card">{profiles.length ? profiles.map(profile => <div className="activity-row" key={profile.id}><div className={`activity-dot ${profile.active ? 'violet' : 'blue-dot'}`}/><div><strong>{profile.name}</strong><p>{profile.active ? 'Active profile' : 'Inactive profile'}</p></div><button className="text-button" onClick={() => void activateProfile(profile)}>{profile.active ? 'Deactivate' : 'Activate'}</button></div>) : <div className="empty"><div><strong>No search profiles yet</strong><p>Create one to define the kinds of roles you want to find.</p></div></div>}</div>}
      {page === 'Resumes' && <><div className="section-heading"><div><h2>Resume repository</h2><p>Private files saved to your configured storage folder.</p></div><label className="text-button file-action"><Upload size={15}/> Upload resume<input type="file" accept=".pdf,.doc,.docx,.txt" onChange={e => void upload(e.target.files?.[0])}/></label></div><div className="activity-card">{resumes.length ? resumes.map(resume => <div className="activity-row" key={resume.id}><div className="activity-dot blue-dot"/><div><strong>{resume.name}</strong><p>{(resume.size_bytes / 1024).toFixed(0)} KB · Added {new Date(resume.created_at).toLocaleDateString()}</p></div><button className="text-button" onClick={() => void archiveResume(resume)}>Archive</button></div>) : <div className="empty"><div><strong>Your resume library is empty</strong><p>Upload a PDF, DOC, DOCX, or TXT file to get started.</p></div></div>}</div></>}
      <div className="section-heading"><div><h2>Get your workspace ready</h2><p>Start with the foundations for a focused job search.</p></div><button className="text-button" onClick={() => setPage('Settings')}>View setup <ArrowUpRight size={15}/></button></div>
      <div className="setup-grid"><div className="setup-card"><div className="card-icon purple"><Search size={19}/></div><div className="card-copy"><span className="step">STEP 01 · SEARCH</span><h3>Define your target roles</h3><p>Create a search profile with titles, locations, and must-have skills.</p><button className="inline-action" onClick={addProfile}>Create search profile <span>→</span></button></div></div><div className="setup-card"><div className="card-icon blue"><Upload size={19}/></div><div className="card-copy"><span className="step">STEP 02 · PROFILE</span><h3>Add your resume</h3><p>Build your private resume library to power future job matching.</p><label className="inline-action file-action">Upload a resume <span>→</span><input type="file" accept=".pdf,.doc,.docx,.txt" onChange={e => void upload(e.target.files?.[0])}/></label></div></div></div>
      <div className="section-heading recent-heading"><div><h2>Recent activity</h2><p>Your latest workspace updates.</p></div><button className="text-button">All activity <ArrowUpRight size={15}/></button></div>
      <div className="activity-card">{profiles.length === 0 && resumes.length === 0 ? <div className="empty"><div className="empty-icon"><BriefcaseBusiness size={20}/></div><div><strong>Your activity will show up here</strong><p>Create a search profile or upload a resume to get started.</p></div></div> : <>{profiles.slice(0,3).map(item=><div className="activity-row" key={item.id}><div className="activity-dot violet"/><div><strong>Search profile {item.active ? 'activated' : 'created'}</strong><p>{item.name}</p></div><time>Just now</time></div>)}{resumes.slice(0,3).map(item=><div className="activity-row" key={item.id}><div className="activity-dot blue-dot"/><div><strong>Resume added</strong><p>{item.name}</p></div><time>{new Date(item.created_at).toLocaleDateString()}</time></div>)}</>}</div>
      <div className="footer-note">Your career data stays in your configured workspace storage.</div></section></main></div>;
}
