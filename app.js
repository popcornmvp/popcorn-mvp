/* Popcorn MVP Frontend (vanilla JS)
   Works with backend at http://127.0.0.1:8000
*/

const API = (localStorage.getItem('apiBase') || 'http://127.0.0.1:8000').replace(/\/$/, '');

function qs(sel){ return document.querySelector(sel); }
function el(tag, attrs={}, children=[]){
  const n = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs||{})){
    if (k === 'class') n.className = v;
    else if (k === 'html') n.innerHTML = v;
    else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.substring(2), v);
    else n.setAttribute(k, v);
  }
  for (const c of (children||[])) n.append(c);
  return n;
}

function toast(msg, type=''){
  const t = qs('#toast');
  t.textContent = msg;
  t.className = `toast ${type}`;
  t.classList.remove('hidden');
  setTimeout(()=> t.classList.add('hidden'), 3200);
}

function getToken(){ return localStorage.getItem('token'); }
function setToken(tok){ localStorage.setItem('token', tok); }
function clearToken(){ localStorage.removeItem('token'); }

async function api(path, {method='GET', headers={}, body=null, auth=true}={}){
  const h = {'Content-Type': 'application/json', ...headers};
  if (auth && getToken()) h['Authorization'] = `Bearer ${getToken()}`;

  const res = await fetch(API + path, {
    method,
    headers: h,
    body: body ? (typeof body === 'string' ? body : JSON.stringify(body)) : null,
  });

  if (!res.ok){
    let detail = '';
    try{
      const j = await res.json();
      detail = j.detail || JSON.stringify(j);
    } catch { detail = await res.text(); }
    throw new Error(detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return null;
  return await res.json();
}

function setNav(user){
  const nav = qs('#nav');
  nav.innerHTML = '';
  const links = [];

  const add = (label, hash) => links.push(el('a', {href: hash, class:'btn'}, [label]));

  add('Dating', '#/dating');
  add('Group', '#/group');
  add('Family', '#/family');
  add('Chats', '#/chats');
  add('Profile', '#/profile');
  add('Verify', '#/verify');

  if (user){
    links.push(el('button', {class:'btn ghost', onclick: ()=>{ clearToken(); location.hash = '#/'; }}, ['Logout']));
  } else {
    links.push(el('a', {href:'#/login', class:'btn'}, ['Login']));
  }

  for (const a of links) nav.append(a);
}

function card(title, subtitle, children=[]){
  return el('div', {class:'card'}, [
    el('div', {class:'row'}, [
      el('div', {}, [el('div', {class:'h3', html: escapeHtml(title)}), el('div',{class:'muted', html: escapeHtml(subtitle||'')})]),
    ]),
    ...children,
  ]);
}

function escapeHtml(s){
  return (s ?? '').toString()
    .replaceAll('&','&amp;')
    .replaceAll('<','&lt;')
    .replaceAll('>','&gt;')
    .replaceAll('"','&quot;')
    .replaceAll("'",'&#39;');
}

function csvToList(v){
  return (v||'')
    .split(',')
    .map(x=>x.trim())
    .filter(Boolean)
    .slice(0, 3);
}

function listToCsv(arr){
  return (arr||[]).join(', ');
}

async function requireUser(){
  if (!getToken()) throw new Error('Please log in.');
  return await api('/me');
}

// ------------------ Views ------------------

async function viewHome(){
  setNav(null);
  const v = qs('#view');
  v.innerHTML='';
  v.append(
    card('Movie-lovers matching, made for real theater meetups',
      'This is a developer MVP. Create 2–3 test accounts and see how matching + meetups work.',
      [
        el('div', {class:'grid'}, [
          card('1) Create account', 'Choose 3 genres, actors, directors, movies', [
            el('a', {href:'#/register', class:'btn'}, ['Register']),
          ]),
          card('2) Verify (simulated)', 'Messaging + RSVP are gated by verification level', [
            el('a', {href:'#/verify', class:'btn'}, ['Verification']),
          ]),
          card('3) Explore modes', 'Dating (matches), Group + Family (meetups)', [
            el('a', {href:'#/dating', class:'btn'}, ['Start']),
          ]),
        ]),
        el('div', {class:'spacer'}),
        el('div', {class:'muted'}, { })
      ]
    ),
    card('App names (safer than “Popcorn”)', 'A few ownable options', [
      el('div', {class:'list'}, [
        el('div', {class:'pill'}, ['ReelMeet']),
        el('div', {class:'pill'}, ['SceneMate']),
        el('div', {class:'pill'}, ['FirstCut']),
        el('div', {class:'pill'}, ['CinemaCircle']),
        el('div', {class:'pill'}, ['Reel Chemistry']),
        el('div', {class:'pill'}, ['Matinee']),
      ])
    ]),
  );
}

function authForm({title, isRegister=false}){
  const email = el('input', {placeholder:'Email', type:'email'});
  const name = el('input', {placeholder:'Display name'});
  const city = el('input', {placeholder:'City (optional)'});
  const pw = el('input', {placeholder:'Password', type:'password'});

  const genres = el('input', {placeholder:'3 favorite genres (comma separated)'});
  const actors = el('input', {placeholder:'3 favorite actors (comma separated)'});
  const directors = el('input', {placeholder:'3 favorite directors (comma separated)'});
  const movies = el('input', {placeholder:'3 favorite movies (comma separated)'});

  const mode = el('select', {}, [
    el('option', {value:'dating'}, ['Dating']),
    el('option', {value:'group'}, ['Group']),
    el('option', {value:'family'}, ['Family']),
  ]);

  const btn = el('button', {class:'btn'}, [isRegister ? 'Create account' : 'Login']);

  const form = el('div', {class:'form'}, [
    el('div', {class:'h3'}, [title]),
    email,
    ...(isRegister ? [name, city] : []),
    pw,
    ...(isRegister ? [
      el('div', {class:'muted'}, ['Your movie taste (pick 3 each)']),
      genres, actors, directors, movies,
      el('div', {class:'muted'}, ['Default mode']),
      mode,
    ] : []),
    btn,
    el('div', {class:'muted'}, [
      isRegister ? el('a', {href:'#/login'}, ['Already have an account? Login']) : el('a', {href:'#/register'}, ['New here? Register']),
    ])
  ]);

  btn.addEventListener('click', async ()=>{
    try{
      if (isRegister){
        const payload = {
          email: email.value.trim(),
          password: pw.value,
          display_name: name.value.trim() || 'Movie Lover',
          city: city.value.trim() || null,
          preferred_mode: mode.value,
          genres: csvToList(genres.value),
          actors: csvToList(actors.value),
          directors: csvToList(directors.value),
          movies: csvToList(movies.value),
        };
        await api('/auth/register', {method:'POST', auth:false, body:payload});
      }

      // login
      const formData = new URLSearchParams();
      formData.set('username', email.value.trim());
      formData.set('password', pw.value);

      const res = await fetch(API + '/auth/token', {
        method: 'POST',
        headers: {'Content-Type':'application/x-www-form-urlencoded'},
        body: formData.toString(),
      });
      if (!res.ok){
        const j = await res.json().catch(()=>({detail:'Login failed'}));
        throw new Error(j.detail || 'Login failed');
      }
      const j = await res.json();
      setToken(j.access_token);
      toast('Logged in!');
      location.hash = '#/profile';

    } catch (e){
      toast(e.message || 'Something went wrong', 'bad');
    }
  });

  return card(title, isRegister ? 'Create your taste profile for matching' : 'Welcome back', [form]);
}

async function viewLogin(){
  setNav(null);
  const v = qs('#view');
  v.innerHTML='';
  v.append(authForm({title:'Login', isRegister:false}));
}

async function viewRegister(){
  setNav(null);
  const v = qs('#view');
  v.innerHTML='';
  v.append(authForm({title:'Create account', isRegister:true}));
}

async function viewProfile(){
  try{
    const me = await requireUser();
    setNav(me);

    const v = qs('#view');
    v.innerHTML='';

    const name = el('input', {value: me.display_name || '', placeholder:'Display name'});
    const city = el('input', {value: me.city || '', placeholder:'City'});
    const genres = el('input', {value: listToCsv(me.genres), placeholder:'3 favorite genres'});
    const actors = el('input', {value: listToCsv(me.actors), placeholder:'3 favorite actors'});
    const directors = el('input', {value: listToCsv(me.directors), placeholder:'3 favorite directors'});
    const movies = el('input', {value: listToCsv(me.movies), placeholder:'3 favorite movies'});

    const mode = el('select', {}, [
      el('option', {value:'dating'}, ['Dating']),
      el('option', {value:'group'}, ['Group']),
      el('option', {value:'family'}, ['Family']),
    ]);
    mode.value = me.preferred_mode || 'dating';

    const save = el('button', {class:'btn'}, ['Save profile']);
    save.addEventListener('click', async ()=>{
      try{
        const updated = await api('/me', {
          method:'PUT',
          body:{
            display_name: name.value.trim(),
            city: city.value.trim() || null,
            preferred_mode: mode.value,
            genres: csvToList(genres.value),
            actors: csvToList(actors.value),
            directors: csvToList(directors.value),
            movies: csvToList(movies.value),
          }
        });
        toast('Saved!');
        viewProfile();
      } catch(e){ toast(e.message,'bad'); }
    });

    const pills = (label, ok) => el('div', {class:`pill ${ok? 'ok':'warn'}`}, [label]);
    const ver = me.verification;

    v.append(
      card('Your profile', 'Your “taste DNA” powers matching', [
        el('div',{class:'grid'},[
          card('Basics','',[name,city, el('div',{class:'muted'},['Default mode']), mode, save]),
          card('Taste picks','Pick 3 each (comma separated)', [genres,actors,directors,movies]),
          card('Verification status','Messaging/meetups are gated', [
            el('div',{class:'list'},[
              pills(`Email: ${ver.email_verified ? 'Verified' : 'Not verified'}`, ver.email_verified),
              pills(`Phone: ${ver.phone_verified ? 'Verified' : 'Not verified'}`, ver.phone_verified),
              pills(`ID: ${ver.id_verified ? 'Verified' : 'Not verified'}`, ver.id_verified),
              pills(`Liveness: ${ver.liveness_verified ? 'Verified' : 'Not verified'}`, ver.liveness_verified),
              pills(`Trust score: ${ver.trust_score}`, true),
            ]),
            el('a',{href:'#/verify', class:'btn'},['Go to verification'])
          ])
        ])
      ])
    );

  } catch (e){
    toast(e.message || 'Please log in', 'bad');
    location.hash = '#/login';
  }
}

async function viewVerify(){
  try{
    const me = await requireUser();
    setNav(me);
    const v = qs('#view');
    v.innerHTML='';

    const help = el('div',{class:'muted'},[
      'This MVP simulates verification steps. In production you’d integrate a provider for ID + liveness, and enforce strict policies.'
    ]);

    const makeBtn = (label, action, enabled=true) => {
      const b = el('button', {class:`btn ${enabled? '' : 'ghost'}`}, [label]);
      b.disabled = !enabled;
      b.addEventListener('click', async ()=>{
        try{
          await api('/verification/complete', {method:'POST', body:{step: action}});
          toast('Updated verification');
          viewVerify();
        } catch(e){ toast(e.message,'bad'); }
      });
      return b;
    }

    const ver = me.verification;

    v.append(
      card('Verification', 'Unlock messaging and meetup RSVPs', [
        help,
        el('div',{class:'spacer'}),
        card('Step 1: Email + Phone', 'Required to start messaging', [
          el('div',{class:'row'},[
            makeBtn(ver.email_verified ? 'Email verified ✅' : 'Verify email', 'email', !ver.email_verified),
            makeBtn(ver.phone_verified ? 'Phone verified ✅' : 'Verify phone', 'phone', !ver.phone_verified),
          ]),
        ]),
        card('Step 2: Government ID', 'Required to RSVP / create meetups', [
          makeBtn(ver.id_verified ? 'ID verified ✅' : 'Verify government ID', 'id', !ver.id_verified),
        ]),
        card('Step 3: Live selfie (liveness)', 'Required to host meetups', [
          makeBtn(ver.liveness_verified ? 'Liveness verified ✅' : 'Complete liveness check', 'liveness', !ver.liveness_verified),
        ]),
        el('div',{class:'muted'},['Tip: create multiple accounts, then verify at different levels to see the gates in action.']),
      ])
    );

  } catch(e){
    toast('Please log in','bad');
    location.hash = '#/login';
  }
}

function scoreLabel(score){
  const pct = Math.round(score*100);
  if (pct >= 70) return ['High match', 'ok'];
  if (pct >= 45) return ['Good match', 'warn'];
  return ['Low match', 'bad'];
}

async function viewDating(){
  try{
    const me = await requireUser();
    setNav(me);
    const v = qs('#view');
    v.innerHTML='';

    const matches = await api('/matches?limit=25');

    const list = el('div', {class:'grid'}, matches.map(m=>{
      const [lbl, cls] = scoreLabel(m.score);
      const c = card(m.user.display_name, `${lbl} • ${(m.score*100).toFixed(0)}% • ${m.user.city || 'City unknown'}`, [
        el('div',{class:'list'},[
          el('div',{class:'pill'},[`Genres: ${m.user.genres.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Actors: ${m.user.actors.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Directors: ${m.user.directors.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Movies: ${m.user.movies.join(' / ') || '—'}`]),
        ]),
        el('div',{class:'row'},[
          el('button',{class:'btn'},['Like']),
          el('button',{class:'btn ghost'},['Pass']),
          el('a',{href:`#/profile/${m.user.id}`, class:'btn ghost'},['Details'])
        ])
      ]);
      c.querySelector('.h3').classList.add('h3');
      c.classList.add('card');
      c.querySelector('.row button.btn').addEventListener('click', async()=>{
        try{
          await api('/swipe', {method:'POST', body:{target_user_id:m.user.id, action:'like'}});
          toast('Liked');
          viewDating();
        }catch(e){ toast(e.message,'bad'); }
      });
      c.querySelector('.row button.btn.ghost').addEventListener('click', async()=>{
        try{
          await api('/swipe', {method:'POST', body:{target_user_id:m.user.id, action:'pass'}});
          toast('Passed');
          viewDating();
        }catch(e){ toast(e.message,'bad'); }
      });
      return c;
    }));

    v.append(
      card('Dating', 'Swipe based on movie taste. Mutual likes create a match + chat.', [
        el('div',{class:'muted'},['Matching weights: Genres 30%, Movies 30%, Actors 20%, Directors 20%.']),
      ]),
      matches.length ? list : card('No matches yet', 'Create another test account with different taste picks.', [
        el('a',{href:'#/register', class:'btn'},['Create another account'])
      ])
    );

  } catch(e){
    toast('Please log in','bad');
    location.hash = '#/login';
  }
}

async function viewUserDetails(userId){
  try{
    const me = await requireUser();
    setNav(me);
    const u = await api(`/users/${userId}`);
    const v = qs('#view');
    v.innerHTML='';

    v.append(
      card(u.display_name, `${u.city || 'City unknown'} • Taste profile`, [
        el('div',{class:'list'},[
          el('div',{class:'pill'},[`Genres: ${u.genres.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Actors: ${u.actors.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Directors: ${u.directors.join(' / ') || '—'}`]),
          el('div',{class:'pill'},[`Movies: ${u.movies.join(' / ') || '—'}`]),
        ]),
        el('a',{href:'#/dating', class:'btn ghost'},['Back to Dating'])
      ])
    );

  } catch(e){
    toast(e.message,'bad');
    location.hash = '#/dating';
  }
}

function meetupForm(mode){
  const title = el('input', {placeholder:'Event title (e.g., Comedy Night @ AMC)'});
  const city = el('input', {placeholder:'City'});
  const theater = el('input', {placeholder:'Theater name'});
  const movie = el('input', {placeholder:'Movie'});
  const showtime = el('input', {placeholder:'Showtime (YYYY-MM-DD HH:MM)'});
  const cap = el('input', {placeholder:'Capacity', type:'number', value:'8', min:'2', max:'50'});

  const btn = el('button', {class:'btn'}, ['Create meetup']);

  const wrapper = el('div', {class:'card'}, [
    el('div', {class:'h3'}, [`Create ${mode} meetup`]),
    el('div', {class:'muted'}, ['Hosting requires verification level 4 (email + phone + ID + liveness).']),
    title, city, theater, movie, showtime, cap,
    btn
  ]);

  btn.addEventListener('click', async()=>{
    try{
      const payload = {
        mode,
        title: title.value.trim() || `${mode} movie meetup`,
        city: city.value.trim() || null,
        theater_name: theater.value.trim() || null,
        movie_title: movie.value.trim() || null,
        showtime: showtime.value.trim() || null,
        capacity: parseInt(cap.value||'8',10),
      };
      await api('/meetups', {method:'POST', body: payload});
      toast('Meetup created');
      location.hash = `#/${mode}`;
    } catch(e){ toast(e.message,'bad'); }
  });

  return wrapper;
}

async function viewMeetups(mode){
  try{
    const me = await requireUser();
    setNav(me);
    const v = qs('#view');
    v.innerHTML='';

    const meetups = await api(`/meetups?mode=${mode}`);

    const list = el('div', {class:'grid'}, meetups.map(m=>{
      const subtitle = `${m.city || 'City'} • ${m.theater_name || 'Theater TBD'} • ${m.movie_title || 'Movie TBD'} • ${m.showtime || 'Time TBD'}`;
      const host = m.host_user.display_name;
      const c = card(m.title, subtitle, [
        el('div',{class:'muted'},[`Host: ${host} • Going: ${m.going_count}/${m.capacity}`]),
        el('div',{class:'row'},[
          el('button',{class:'btn'},['RSVP Going']),
        ])
      ]);
      c.querySelector('button.btn').addEventListener('click', async()=>{
        try{
          await api(`/meetups/${m.id}/rsvp`, {method:'POST'});
          toast('RSVP’d');
          viewMeetups(mode);
        }catch(e){ toast(e.message,'bad'); }
      });
      return c;
    }));

    v.append(
      card(mode === 'group' ? 'Group meetups' : (mode === 'family' ? 'Family meetups' : 'Meetups'),
        'Browse and RSVP. Hosting is verification-gated.',
        [
          meetupForm(mode),
        ]
      ),
      meetups.length ? list : card('No meetups yet', 'Be the first host (after verifying).', [])
    );

  } catch(e){
    toast('Please log in','bad');
    location.hash = '#/login';
  }
}

async function viewChats(){
  try{
    const me = await requireUser();
    setNav(me);
    const v = qs('#view');
    v.innerHTML='';

    const chats = await api('/chats');

    v.append(card('Chats', 'Chats appear after mutual likes (both swipe Like).', []));

    if (!chats.length){
      v.append(card('No chats yet', 'Go to Dating, like someone, then log into the other account and like back.', [
        el('a',{href:'#/dating', class:'btn'},['Go to Dating'])
      ]));
      return;
    }

    const list = el('div',{class:'grid'}, chats.map(c=>{
      const who = (c.user_a.id === me.id) ? c.user_b : c.user_a;
      return card(who.display_name, c.last_message ? `Last: ${c.last_message.body}` : 'No messages yet', [
        el('a', {href:`#/chat/${c.id}`, class:'btn'}, ['Open chat'])
      ]);
    }));

    v.append(list);

  } catch(e){
    toast('Please log in','bad');
    location.hash = '#/login';
  }
}

async function viewChat(chatId){
  try{
    const me = await requireUser();
    setNav(me);
    const v = qs('#view');
    v.innerHTML='';

    const chat = await api(`/chats/${chatId}`);
    const other = (chat.user_a.id === me.id) ? chat.user_b : chat.user_a;

    const msgs = el('div', {class:'messages'});
    for (const m of chat.messages){
      msgs.append(el('div', {class:`msg ${m.sender_user_id === me.id ? 'me' : 'them'}`}, [
        el('div', {class:'muted', html: escapeHtml(m.created_at)}),
        el('div', {html: escapeHtml(m.body)})
      ]));
    }

    const input = el('input', {placeholder:'Write a message…'});
    const send = el('button', {class:'btn'}, ['Send']);

    send.addEventListener('click', async()=>{
      try{
        if (!input.value.trim()) return;
        await api(`/chats/${chatId}/messages`, {method:'POST', body:{body: input.value.trim()}});
        input.value='';
        viewChat(chatId);
      }catch(e){ toast(e.message,'bad'); }
    });

    v.append(
      card(`Chat with ${other.display_name}`, 'Messaging requires verification level 2 (email + phone).', [
        msgs,
        el('div', {class:'row'}, [input, send]),
        el('a',{href:'#/chats', class:'btn ghost'},['Back to chats'])
      ])
    );

  } catch(e){
    toast(e.message,'bad');
    location.hash = '#/chats';
  }
}

// -------------- Router --------------

async function route(){
  const hash = location.hash || '#/';

  // Try to pre-load current user if token exists (for nav)
  let me = null;
  if (getToken()){
    try{ me = await api('/me'); } catch { /* ignore */ }
  }
  setNav(me);

  const parts = hash.replace('#/','').split('/').filter(Boolean);
  const [a,b] = parts;

  if (!a) return viewHome();
  if (a === 'login') return viewLogin();
  if (a === 'register') return viewRegister();
  if (a === 'profile' && b) return viewUserDetails(b);
  if (a === 'profile') return viewProfile();
  if (a === 'verify') return viewVerify();
  if (a === 'dating') return viewDating();
  if (a === 'group') return viewMeetups('group');
  if (a === 'family') return viewMeetups('family');
  if (a === 'chats') return viewChats();
  if (a === 'chat' && b) return viewChat(b);

  return viewHome();
}

window.addEventListener('hashchange', route);
route();
