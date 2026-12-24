import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { EMPTY, expand, reduce } from 'rxjs';
import { Page } from '../students/student-service';

export interface Evaluation {
  id: number;
  title: string;
  classroom_name: string;
  subject_name: string;
  period: string;
  max_score: string;
}

export interface Row {
  student: number;
  matricule: string;
  name: string;
  score: number | null;
  comment: string;
}

export interface Assignment {
  classroom: number;
  classroom_name: string;
  subject: number;
  subject_name: string;
}

export interface NewEvaluation {
  title: string;
  evaluation_type: string;
  period: string;
  date: string;
  max_score: number;
  coefficient: number;
  classroom: number;
  subject: number;
}

@Injectable({ providedIn: 'root' })
export class GradeService {
  private http = inject(HttpClient);

  // Parcourt toutes les pages de l'API
  evaluations() {
    const get = (page: number) =>
      this.http.get<Page<Evaluation>>('/api/evaluations/', { params: { page } });
    let page = 1;
    return get(1).pipe(
      expand((res) => (res.next ? get(++page) : EMPTY)),
      reduce((all, res) => all.concat(res.results), [] as Evaluation[]),
    );
  }

  assignments() {
    return this.http.get<Assignment[]>('/api/evaluations/affectations/');
  }

  create(evaluation: NewEvaluation) {
    return this.http.post<Evaluation>('/api/evaluations/', evaluation);
  }

  rows(id: number) {
    return this.http.get<Row[]>(`/api/evaluations/${id}/notes/`);
  }

  save(id: number, rows: Row[]) {
    return this.http.put<Row[]>(`/api/evaluations/${id}/notes/`, rows);
  }
}
