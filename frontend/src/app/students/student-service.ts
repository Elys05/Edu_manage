import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';

export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Student {
  id: number;
  matricule: string;
  classroom_name?: string | null;
  current_class: number | null;
  user_details: { first_name: string; last_name: string; email: string; phone: string };
}

export interface NewStudent {
  first_name: string;
  last_name: string;
  username: string;
  email: string;
  password: string;
  matricule: string;
  current_class_id: number | null;
}

@Injectable({ providedIn: 'root' })
export class StudentService {
  private http = inject(HttpClient);

  list(page: number, search: string) {
    return this.http.get<Page<Student>>('/api/eleves/', { params: { page, search } });
  }

  create(student: NewStudent) {
    return this.http.post<Student>('/api/eleves/', student);
  }

  update(id: number, changes: object) {
    return this.http.patch<Student>(`/api/eleves/${id}/`, changes);
  }

  remove(id: number) {
    return this.http.delete(`/api/eleves/${id}/`);
  }

  classes() {
    return this.http.get<Page<{ id: number; name: string }>>('/api/classes/');
  }

  profile() {
    return this.http.get<{ role: string }>('/api/auth/profile');
  }
}
