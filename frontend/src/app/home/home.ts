import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Auth } from '../auth/auth';

@Component({
  selector: 'app-home',
  imports: [RouterLink],
  template: `
    <header>
      <span class="brand">EduManage</span>
      <a class="login" [routerLink]="auth.token ? '/' : '/login'">{{ auth.token ? 'Mon espace' : 'Se connecter' }}</a>
    </header>

    <section class="hero">
      <div>
        <h1>La vie de l'école, claire pour tout le monde.</h1>
        <p>Une plateforme de gestion scolaire pensée pour les établissements d'Afrique de l'Ouest :
          simple, légère et utilisable sur téléphone.</p>
        <div class="toolbar">
          <a class="button" routerLink="/login">Se connecter</a>
          <a class="button outline" routerLink="/inscription">Créer un compte</a>
        </div>
      </div>
      <figure class="card">
        <figcaption>Exemple de bulletin</figcaption>
        <table>
          <tbody>
            <tr><td>Mathématiques</td><td>15,50</td></tr>
            <tr><td>Français</td><td>13,00</td></tr>
            <tr><td>Anglais</td><td>14,25</td></tr>
          </tbody>
        </table>
        <p><strong>Mention : Tableau d'honneur</strong></p>
      </figure>
    </section>

    <main>
      <h2>Chacun son espace</h2>
      <div class="grid">
        @for (r of roles; track r.title) {
          <section class="card">
            <strong>{{ r.title }}</strong>
            <span>{{ r.text }}</span>
          </section>
        }
      </div>
    </main>
  `,
  styles: `
    .login { color: #fff; }
    .hero { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 32px; align-items: center;
      max-width: 960px; margin: 0 auto; padding: 48px 16px; }
    .hero h1 { font-size: clamp(2rem, 5vw, 3rem); margin: 0 0 12px; }
    .button { background: var(--green); color: #fff; border: 1px solid var(--green); border-radius: 8px; padding: 12px 18px; text-decoration: none; }
    .outline { background: transparent; color: var(--green); }
    figure { margin: 0; transform: rotate(1.5deg); box-shadow: 0 12px 30px rgb(20 33 61 / .12); border-top: 6px solid var(--ochre); }
    figcaption { font-family: Georgia, serif; font-size: 1.2rem; margin-bottom: 8px; }
    td:last-child { text-align: right; font-variant-numeric: tabular-nums; }
  `,
})
export class Home {
  auth = inject(Auth);

  roles = [
    { title: 'Administration', text: 'Inscriptions, classes, comptes et rapports.' },
    { title: 'Enseignants', text: 'Appel, évaluations et saisie des notes.' },
    { title: 'Élèves', text: 'Notes, bulletins, emploi du temps et annonces.' },
    { title: 'Parents', text: 'Résultats et absences de leurs enfants.' },
  ];
}
