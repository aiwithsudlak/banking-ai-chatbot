import { useEffect, useRef, useState } from 'react';
import {
  ArrowDown, ArrowRight, ArrowUpRight, BadgeCheck, Banknote, BarChart3,
  BriefcaseBusiness, ChevronDown, ChevronRight, CircleHelp, CreditCard,
  Globe2, Headphones, Menu, MessageCircle, PiggyBank, ShieldCheck,
  RotateCcw, Smartphone, Sparkles, Wallet, X,
} from 'lucide-react';
import { ChatApiError, ChatCitation, ChatVersion, sendChatMessage } from './api';

type ChatMessage = {
  role: 'bot' | 'user';
  text: string;
  options?: string[];
  citations?: ChatCitation[];
};

const welcomeMessage: ChatMessage = {
  role: 'bot',
  text: 'Welcome to Lala Bank. Do you agree to the chat terms?',
  options: ['Agree', "I don't agree"],
};

const navItems = [
  { label: 'Personal', links: ['Everyday banking', 'Savings accounts', 'Fixed deposits', 'Cards'] },
  { label: 'Borrow', links: ['Personal loans', 'Home finance', 'Loan support'] },
  { label: 'International', links: ['Global transfers', 'NRI banking', 'Foreign exchange'] },
  { label: 'Ways to bank', links: ['Mobile banking', 'Internet banking', 'Help with payments'] },
];

const services = [
  { icon: Wallet, title: 'Everyday accounts', text: 'A simpler way to manage the money you use every day.', tag: 'BANK ACCOUNTS' },
  { icon: PiggyBank, title: 'Save for more', text: 'Build a savings habit with options for your next milestone.', tag: 'SAVINGS' },
  { icon: CreditCard, title: 'Cards for your life', text: 'Explore convenient ways to pay, shop and stay in control.', tag: 'CARDS' },
  { icon: BriefcaseBusiness, title: 'Personal finance', text: 'Understand borrowing options and plan your next move.', tag: 'LOANS' },
];

const quickLinks = [
  { icon: Banknote, title: 'Check account balance', desc: 'Learn how to view your balance securely.' },
  { icon: CreditCard, title: 'Card support', desc: 'Find help for card payments and common questions.' },
  { icon: Globe2, title: 'International transfers', desc: 'Explore ways to send money across borders.' },
  { icon: CircleHelp, title: 'Help and support', desc: 'Find answers and ways to contact our team.' },
];

function Brand() {
  return (
    <a className="brand" href="#home" aria-label="Lala Bank home">
      <span className="brand-mark"><span>L</span><i /></span>
      <span className="brand-name">lala<span>bank</span></span>
    </a>
  );
}

function App() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeMenu, setActiveMenu] = useState<string | null>(null);
  const [chatOpen, setChatOpen] = useState(false);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [chatVersion, setChatVersion] = useState<ChatVersion>('v1');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([welcomeMessage]);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, busy]);

  async function askAssistant(question: string) {
    const clean = question.trim();
    if (!clean || busy) return;
    setMessages((current) => [
      ...current,
      { role: 'user', text: clean },
    ]);
    setInput('');
    setBusy(true);
    try {
      const data = await sendChatMessage(clean, sessionId, chatVersion);
      setSessionId(data.session_id);
      setMessages((current) => [
        ...current,
        {
          role: 'bot',
          text: data.reply,
          options: data.options,
          citations: data.citations,
        },
      ]);
    } catch (error) {
      const errorMessage =
        error instanceof ChatApiError
          ? `${error.message} (HTTP ${error.status}).`
          : "I couldn't get a response from the chat service. Please try again in a moment.";
      const requestReference =
        error instanceof ChatApiError && error.requestId
          ? ` Reference: ${error.requestId}.`
          : '';
      setMessages((current) => [...current, {
        role: 'bot',
        text: `${errorMessage}${requestReference}`,
      }]);
    } finally {
      setBusy(false);
    }
  }

  function startNewChat() {
    setSessionId(null);
    setInput('');
    setMessages([welcomeMessage]);
  }

  function changeChatVersion(version: ChatVersion) {
    if (version === chatVersion || busy) return;
    setChatVersion(version);
    setSessionId(null);
    setMessages([welcomeMessage]);
  }

  function chooseOption(option: string) {
    void askAssistant(option);
  }

  return (
    <div id="home">
      <div className="announcement"><span className="announcement-dot" /> Welcome to a more thoughtful way to bank <a href="#about">Discover Lala Bank <ArrowUpRight size={13} /></a></div>
      <header className="site-header">
        <div className="nav-wrap">
          <Brand />
          <nav className={mobileOpen ? 'main-nav mobile-visible' : 'main-nav'} aria-label="Main navigation">
            {navItems.map((item) => (
              <div className="nav-item" key={item.label}>
                <button className={activeMenu === item.label ? 'nav-link selected' : 'nav-link'} onClick={() => setActiveMenu(activeMenu === item.label ? null : item.label)}>
                  {item.label}<ChevronDown size={14} />
                </button>
                {activeMenu === item.label && <div className="dropdown">{item.links.map((link) => <a key={link} href="#services" onClick={() => { setActiveMenu(null); setMobileOpen(false); }}>{link}<ArrowUpRight size={13} /></a>)}</div>}
              </div>
            ))}
            <a className="nav-link simple-link" href="#support">Help & support</a>
            <div className="mobile-actions"><a className="button button-dark" href="#digital">Log in <ArrowUpRight size={15} /></a></div>
          </nav>
          <div className="nav-actions"><a className="login-link" href="#digital">Log in <ArrowUpRight size={14} /></a><a className="button button-dark nav-cta" href="#services">Explore banking <ArrowRight size={15} /></a></div>
          <button className="mobile-toggle" aria-label="Toggle navigation" onClick={() => setMobileOpen(!mobileOpen)}>{mobileOpen ? <X /> : <Menu />}</button>
        </div>
      </header>

      <main>
        <section className="hero section-shell">
          <div className="hero-copy">
            <div className="eyebrow"><span /> BANKING, WITH A HUMAN TOUCH</div>
            <h1>Make room for<br /><em>what matters.</em></h1>
            <p className="hero-lede">Your money should move with your life. Discover straightforward banking designed around your everyday.</p>
            <div className="hero-actions"><a className="button button-lime" href="#services">Explore our services <ArrowRight size={16} /></a><a className="text-link" href="#about">Get to know us <ArrowUpRight size={15} /></a></div>
            <div className="hero-note"><ShieldCheck size={17} /><span>Thoughtful tools. Clear information. Banking on your terms.</span></div>
          </div>
          <div className="hero-art" aria-label="Illustration of a person planning their finances">
            <div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" />
            <div className="art-sun" />
            <div className="art-card card-back"><span className="tiny-chip" /><span className="card-lines" /></div>
            <div className="art-card card-front"><div className="card-top"><span className="card-logo">lala.</span><span className="card-contactless">)))</span></div><div className="card-chip" /><div className="card-number">•••• &nbsp; •••• &nbsp; •••• &nbsp; 2048</div><div className="card-bottom"><span>LALA BANK</span><span>VIRTUAL CONCEPT</span></div></div>
            <div className="float-pill pill-safe"><BadgeCheck size={15} /> Your goals, in focus</div>
            <div className="float-pill pill-growth"><BarChart3 size={16} /><span><b>Small steps.</b><small>Big possibilities.</small></span></div>
            <div className="art-caption">A little more clarity<br />for every next step.</div>
          </div>
          <div className="hero-bottom"><span>01 / 04</span><div className="hero-progress"><i /></div><span>YOUR NEXT CHAPTER</span><ArrowDown size={16} /></div>
        </section>

        <section className="trust-strip"><div><span className="trust-icon"><ShieldCheck /></span><span><b>Clarity comes first</b><small>Understand your options</small></span></div><div><span className="trust-icon"><Smartphone /></span><span><b>Bank around your day</b><small>Digital-first convenience</small></span></div><div><span className="trust-icon"><Headphones /></span><span><b>Here when you need us</b><small>Support that listens</small></span></div></section>

        <section className="section-shell services-section" id="services">
          <div className="section-heading"><div><div className="eyebrow dark-eyebrow">BANKING THAT FITS YOUR LIFE</div><h2>Good things start<br />with <em>a good plan.</em></h2></div><p>From everyday essentials to the plans you’re working towards, explore a range of banking topics in one place.</p></div>
          <div className="service-grid">{services.map(({ icon: Icon, title, text, tag }, index) => <a href="#support" className={`service-card service-${index + 1}`} key={title}><div className="service-card-top"><span className="service-icon"><Icon size={22} /></span><span className="service-tag">{tag}</span></div><h3>{title}</h3><p>{text}</p><span className="round-arrow"><ArrowUpRight size={18} /></span></a>)}</div>
        </section>

        <section className="feature-band" id="about"><div className="feature-inner section-shell"><div className="feature-visual"><div className="feature-circle"><div className="feature-plant plant-a" /><div className="feature-plant plant-b" /><div className="feature-sun" /><div className="feature-word">YOUR<br /><i>PACE.</i></div></div><span className="feature-stamp">MADE FOR<br />REAL LIFE</span></div><div className="feature-copy"><div className="eyebrow"><span /> A BANKING PARTNER, NOT JUST AN APP</div><h2>Money is personal.<br /><em>Banking should be too.</em></h2><p>We believe good banking starts with listening. Lala Bank is a concept built around clear choices, helpful guidance and a calmer digital experience.</p><a href="#support" className="button button-lime">See how we can help <ArrowRight size={16} /></a></div></div></section>

        <section className="section-shell quick-section" id="digital"><div className="quick-heading"><div><div className="eyebrow dark-eyebrow">A GOOD PLACE TO START</div><h2>What can we help<br />you <em>with today?</em></h2></div><a href="#support" className="text-link">Visit help centre <ArrowUpRight size={15} /></a></div><div className="quick-grid">{quickLinks.map(({ icon: Icon, title, desc }) =>         <button className="quick-link" key={title} onClick={() => setChatOpen(true)}><span className="quick-icon"><Icon size={21} /></span><span className="quick-text"><b>{title}</b><small>{desc}</small></span><ChevronRight className="quick-chevron" size={19} /></button>)}</div></section>

        <section className="support-band" id="support"><div className="section-shell support-inner"><div><div className="eyebrow"><span /> WE'RE HERE TO HELP</div><h2>Questions happen.<br /><em>We're all ears.</em></h2><p>Explore common banking topics or start a conversation with our virtual assistant.</p></div><div className="support-actions"><button className="button button-lime" onClick={() => setChatOpen(true)}>Chat with Lala <MessageCircle size={16} /></button><a className="support-secondary" href="mailto:hello@lalabank.example">Contact support <ArrowUpRight size={15} /></a></div></div></section>
      </main>

      <footer className="footer"><div className="section-shell"><div className="footer-main"><div className="footer-brand-col"><Brand /><p>Banking that moves with you.<br />A little more human, every day.</p><span className="concept-label">CONCEPT WEBSITE · NOT A REAL BANK</span></div><div className="footer-col"><b>Explore</b><a href="#services">Accounts</a><a href="#services">Savings</a><a href="#services">Cards</a><a href="#services">Loans</a></div><div className="footer-col"><b>Ways to bank</b><a href="#digital">Digital banking</a><a href="#digital">Mobile experience</a><a href="#support">Help centre</a><a href="#support">Contact us</a></div><div className="footer-col"><b>Important information</b><a href="#footer-note">Privacy notice</a><a href="#footer-note">Terms of use</a><a href="#footer-note">Security</a><a href="#footer-note">Accessibility</a></div><div className="footer-contact"><span>LET'S TALK</span><a href="mailto:hello@lalabank.example">hello@lalabank.example <ArrowUpRight size={14} /></a><small>Support details shown are illustrative.</small></div></div><div className="footer-bottom" id="footer-note"><span>© 2026 Lala Bank concept. All rights reserved.</span><span>This is a demonstration frontend. No real banking services are offered.</span><span className="footer-made">MADE WITH CARE <Sparkles size={13} /></span></div></div></footer>
      <button className="chat-launcher" aria-label="Open Lala assistant" onClick={() => setChatOpen(true)}><MessageCircle size={21} /><span>Chat with Lala</span><i /></button>
      {chatOpen && (
        <div className="chat-panel" role="dialog" aria-label="Lala virtual assistant">
          <div className="chat-header">
            <div className="chat-avatar">L</div>
            <div className="chat-identity">
              <b>Lala Bank assistant</b>
              <small><i /> Demo · not a real bank</small>
            </div>
            <label className="chat-version-select">
              <span>Version</span>
              <select
                aria-label="Chatbot version"
                value={chatVersion}
                disabled={busy}
                onChange={(event) =>
                  changeChatVersion(event.target.value as ChatVersion)
                }
              >
                <option value="v1">V1 · Basic</option>
                <option value="v2">V2 · Prompt</option>
                <option value="v3">V3 · Agent</option>
              </select>
            </label>
            <button
              aria-label="Start a new chat"
              title="New chat"
              onClick={startNewChat}
              disabled={busy}
            >
              <RotateCcw size={16} />
            </button>
            <button
              aria-label="Close chat"
              onClick={() => setChatOpen(false)}
            >
              <X size={19} />
            </button>
          </div>
          <div className="chat-messages">
            {messages.map((message, index) => (
              <div
                className={`message-row ${message.role}`}
                key={`${index}-${message.text}`}
              >
                <div className="message-bubble">{message.text}</div>
                {message.citations && message.citations.length > 0 && (
                  <div className="chat-citations">
                    <b>Sources</b>
                    {message.citations.map((citation) => (
                      <span key={`${citation.source}-${citation.section ?? ''}`}>
                        {citation.source}
                        {citation.section ? ` · ${citation.section}` : ''}
                      </span>
                    ))}
                  </div>
                )}
                {message.options && index === messages.length - 1 && (
                  <div className="chat-options">
                    {message.options.map((option) => (
                      <button
                        key={option}
                        onClick={() => chooseOption(option)}
                        disabled={busy}
                      >
                        {option}<ChevronRight size={14} />
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {busy && (
              <div className="message-row bot">
                <div className="message-bubble typing">Lala is typing<span> · · ·</span></div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
          <form
            className="chat-input"
            onSubmit={(event) => {
              event.preventDefault();
              void askAssistant(input);
            }}
          >
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Type your question..."
              aria-label="Type your question"
              maxLength={4000}
            />
            <button type="submit" disabled={!input.trim() || busy} aria-label="Send message">
              <ArrowRight size={18} />
            </button>
          </form>
          <div className="chat-disclaimer">
            Demo with sample content. Don’t enter personal or account details.
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
