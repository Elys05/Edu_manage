import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';

// Mise en page commune à la connexion et à l'inscription
@Component({
  selector: 'app-auth-layout',
  imports: [RouterLink],
  template: `
    <div class="page">
      <aside>
        <a class="brand" routerLink="/accueil">EduManage</a>
        <p>Notes, absences, emplois du temps et bulletins de votre établissement, au même endroit.</p>
      </aside>
      <main>
        <h1>{{ title() }}</h1>
        <p>{{ subtitle() }}</p>
        <ng-content />
      </main>
    </div>
  `,
  styles: `
    .page { min-height: 100vh; display: grid; grid-template-columns: minmax(260px, 2fr) 3fr; }
    aside { background: var(--green-dark); color: #fff; padding: 40px; display: flex; flex-direction: column; justify-content: center;
      background-image: repeating-linear-gradient(transparent 0 31px, rgb(255 255 255 / .09) 31px 32px); }
    aside p { font-size: 1.15rem; max-width: 24ch; }
    aside .brand { font-size: 2.2rem; }
    main { width: 100%; max-width: 560px; margin: auto; padding: 32px 20px; }
    @media (max-width: 760px) {
      .page { grid-template-columns: 1fr; align-content: start; }
      aside { padding: 16px 20px; }
      aside p { display: none; }
      aside .brand { font-size: 1.5rem; }
    }
  `,
})
export class AuthLayout {
  title = input.required<string>();
  subtitle = input('');
}
