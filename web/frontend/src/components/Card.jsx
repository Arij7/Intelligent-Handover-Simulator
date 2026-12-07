export default function Card({ title, subtitle, icon: Icon, actions, children, className = '' }) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && (
        <header className="card-head">
          <div className="card-head-main">
            {Icon && (
              <span className="card-icon">
                <Icon size={18} />
              </span>
            )}
            <div>
              {title && <h2 className="card-title">{title}</h2>}
              {subtitle && <p className="card-sub">{subtitle}</p>}
            </div>
          </div>
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      <div className="card-body">{children}</div>
    </section>
  );
}