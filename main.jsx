import React, {useEffect, useState} from "react";
import {createRoot} from "react-dom/client";
import "./style.css";

const API="http://localhost:8000";
async function api(path, options={}, token){
  const headers={"Content-Type":"application/json", ...(options.headers||{})};
  if(token) headers.Authorization=`Bearer ${token}`;
  const r=await fetch(API+path,{...options,headers});
  if(!r.ok) throw new Error((await r.json()).detail||"Request failed");
  return r.json();
}

function Login({onLogin}){
  const [email,setEmail]=useState("admin@example.com"),[pass,setPass]=useState("admin123"),[err,setErr]=useState("");
  const submit=async e=>{e.preventDefault();try{
    const body=new URLSearchParams({username:email,password:pass});
    const r=await fetch(API+"/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body});
    const d=await r.json(); if(!r.ok) throw new Error(d.detail);
    onLogin(d.access_token);
  }catch(x){setErr(x.message)}};
  return <div className="login"><form onSubmit={submit} className="card login-card">
    <h1>IT Support Hub</h1><p>Employee support & asset management</p>
    <label>Email<input value={email} onChange={e=>setEmail(e.target.value)}/></label>
    <label>Password<input type="password" value={pass} onChange={e=>setPass(e.target.value)}/></label>
    {err&&<div className="error">{err}</div>}<button>Sign in</button>
    <small>Demo: admin@example.com / admin123</small>
  </form></div>
}

function App(){
 const [token,setToken]=useState(localStorage.getItem("token")),[tab,setTab]=useState("Dashboard");
 const [dash,setDash]=useState(null),[tickets,setTickets]=useState([]),[assets,setAssets]=useState([]);
 const load=async()=>{try{
   setDash(await api("/dashboard",{},token)); setTickets(await api("/tickets",{},token)); setAssets(await api("/assets",{},token));
 }catch(e){if(e.message.includes("authentication")) logout()}};
 const logout=()=>{localStorage.removeItem("token");setToken(null)};
 useEffect(()=>{if(token)load()},[token]);
 if(!token)return <Login onLogin={t=>{localStorage.setItem("token",t);setToken(t)}}/>;

 const addTicket=async()=>{const title=prompt("Ticket title?"); if(!title)return;
   await api("/tickets",{method:"POST",body:JSON.stringify({title,description:"Created from dashboard",priority:"Medium",status:"Open",requester:"Employee"})},token);load()};
 const addAsset=async()=>{const name=prompt("Asset name?"); if(!name)return;
   const serial=prompt("Serial number?"); if(!serial)return;
   await api("/assets",{method:"POST",body:JSON.stringify({name,category:"Laptop",serial,status:"Available"})},token);load()};
 return <div className="app">
   <aside><h2>Support Hub</h2>{["Dashboard","Tickets","Assets"].map(x=><button className={tab===x?"active":""} onClick={()=>setTab(x)}>{x}</button>)}<button onClick={logout}>Logout</button></aside>
   <main><header><div><h1>{tab}</h1><p>Keep people productive. Keep systems running.</p></div></header>
   {tab==="Dashboard"&&dash&&<><div className="grid">{[
     ["Total Tickets",dash.tickets],["Open",dash.open],["In Progress",dash.in_progress],["Resolved",dash.resolved],["Assets",dash.assets],["Assigned",dash.assigned_assets]
   ].map(([a,b])=><div className="card stat"><span>{a}</span><strong>{b}</strong></div>)}</div>
   <section className="card"><h3>Quick actions</h3><div className="actions"><button onClick={addTicket}>+ New Ticket</button><button onClick={addAsset}>+ Add Asset</button></div></section></>}
   {tab==="Tickets"&&<section className="card"><div className="row"><h3>Support Tickets</h3><button onClick={addTicket}>+ New Ticket</button></div><table><thead><tr><th>ID</th><th>Title</th><th>Requester</th><th>Priority</th><th>Status</th></tr></thead><tbody>{tickets.map(t=><tr><td>#{t.id}</td><td>{t.title}</td><td>{t.requester}</td><td><span className="tag">{t.priority}</span></td><td>{t.status}</td></tr>)}</tbody></table></section>}
   {tab==="Assets"&&<section className="card"><div className="row"><h3>IT Assets</h3><button onClick={addAsset}>+ Add Asset</button></div><table><thead><tr><th>ID</th><th>Asset</th><th>Category</th><th>Serial</th><th>Assigned To</th><th>Status</th></tr></thead><tbody>{assets.map(a=><tr><td>#{a.id}</td><td>{a.name}</td><td>{a.category}</td><td>{a.serial}</td><td>{a.assigned_to||"—"}</td><td>{a.status}</td></tr>)}</tbody></table></section>}
   </main>
 </div>
}
createRoot(document.getElementById("root")).render(<App/>);