import { ArrowUpRight, BookOpen, HeartHandshake, Phone, ShieldCheck, UsersRound } from 'lucide-react'

const supportOptions = [
  { title: 'Talk with someone you trust', body: 'A friend, family member, teacher, or campus counsellor can be a place to begin. You can simply say, “I could use someone to listen.”', icon: UsersRound, tag: 'A first step' },
  { title: 'Find professional support', body: 'A licensed counsellor, psychologist, or doctor can help you explore what is going on and discuss options for care.', icon: HeartHandshake, tag: 'Professional care' },
  { title: 'Learn at your own pace', body: 'Choose reliable wellbeing information from recognised public health organisations. Online information cannot assess or diagnose you.', icon: BookOpen, tag: 'Mental health awareness' },
]

export function ResourcesView() {
  return (
    <div className="view-page resources-page">
      <div className="view-heading-row">
        <div><p className="eyebrow">SUPPORT, WHEN YOU NEED IT</p><h2>You don&apos;t have to do this alone.</h2><p>Different kinds of support can help at different times. Choose what feels right for you.</p></div>
        <span className="section-mark"><HeartHandshake aria-hidden="true" size={20} /></span>
      </div>

      <div className="resource-grid">
        {supportOptions.map(({ title, body, icon: Icon, tag }) => (
          <article className="resource-card" key={title}>
            <div className="resource-card-top"><span className="resource-icon"><Icon aria-hidden="true" size={19} /></span><span>{tag}</span></div>
            <h3>{title}</h3><p>{body}</p>
            <span className="resource-card-rule" />
          </article>
        ))}
      </div>

      <section className="urgent-resource-card">
        <span className="urgent-resource-icon"><ShieldCheck aria-hidden="true" size={20} /></span>
        <div className="urgent-resource-copy"><p className="eyebrow">IMMEDIATE SUPPORT</p><h3>If you or someone else may be in immediate danger</h3><p>Contact your local emergency service or go to the nearest emergency department. If you&apos;re in India, call 112. For mental health support in India, Tele-MANAS can be reached at 14416.</p></div>
        <div className="urgent-resource-actions"><a href="tel:112"><Phone aria-hidden="true" size={16} />Call 112</a><a href="tel:14416">Tele-MANAS 14416 <ArrowUpRight aria-hidden="true" size={15} /></a></div>
      </section>

      <p className="resource-disclaimer">MindMate shares general awareness information only. It does not provide medical advice, diagnosis, or emergency care.</p>
    </div>
  )
}
