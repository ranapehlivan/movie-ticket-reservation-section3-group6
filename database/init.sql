CREATE TABLE customer (
    customer_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    phone VARCHAR(20),
    password VARCHAR(255) NOT NULL
);

CREATE TABLE hall (
    hall_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hall_name VARCHAR(100) NOT NULL UNIQUE,
    total_capacity INT NOT NULL CHECK (total_capacity > 0)
);

CREATE TABLE seat (
    seat_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hall_id INT NOT NULL REFERENCES hall(hall_id),
    row_number VARCHAR(10) NOT NULL,
    seat_number INT NOT NULL CHECK (seat_number > 0),
    UNIQUE (hall_id, row_number, seat_number)
);

CREATE TABLE movie (
    movie_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    genre VARCHAR(50),
    duration INT NOT NULL CHECK (duration > 0),
    release_date DATE,
    director VARCHAR(100),
    synopsis TEXT
);

CREATE TABLE showtime (
    showtime_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    movie_id INT NOT NULL REFERENCES movie(movie_id),
    hall_id INT NOT NULL REFERENCES hall(hall_id),
    screening_date DATE NOT NULL,
    start_time TIME NOT NULL,
    UNIQUE (hall_id, screening_date, start_time)
);

CREATE TABLE ticket (
    ticket_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customer(customer_id),
    showtime_id INT NOT NULL REFERENCES showtime(showtime_id),
    seat_id INT NOT NULL REFERENCES seat(seat_id),
    purchase_date TIMESTAMP NOT NULL,
    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    UNIQUE (showtime_id, seat_id)
);

CREATE TABLE payment (
    payment_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id INT NOT NULL UNIQUE REFERENCES ticket(ticket_id),
    payment_method VARCHAR(50) NOT NULL,
    amount_paid DECIMAL(10,2) NOT NULL CHECK (amount_paid >= 0),
    transaction_status VARCHAR(20) NOT NULL
);

ALTER TABLE customer
ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'customer';
INSERT INTO movie
(title, genre, duration, release_date, director, synopsis)
VALUES
('Scarface', 'Crime / Drama', 170, '1983-12-09',
'Brian De Palma', 'Tony Montana becomes a powerful criminal in Miami.'),

('Psycho', 'Horror / Thriller', 109, '1960-06-16',
'Alfred Hitchcock', 'Marion stays at a strange motel and discovers a secret.'),

('Obsession', 'Horror / Thriller', 108, '2026-05-15',
'Curry Barker', 'One wish changes a man''s life and brings serious problems.'),

('Ayla', 'Drama / War', 125, '2017-10-27',
'Can Ulkay', 'A Turkish soldier takes care of a little girl during the Korean War.'),

('Titanic', 'Romance / Drama', 195, '1997-12-19',
'James Cameron', 'Jack and Rose fall in love on a ship.');


INSERT INTO hall (hall_name, total_capacity)
VALUES
('Salon 1', 20),
('Salon 2', 20),
('VIP Salon', 10),
('Salon 3', 20),
('IMAX Salon', 20);


INSERT INTO seat (hall_id, row_number, seat_number)
VALUES
(1, 'A', 1),
(1, 'A', 2),
(1, 'A', 3),
(1, 'A', 4),
(1, 'A', 5),

(2, 'A', 1),
(2, 'A', 2),
(2, 'A', 3),
(2, 'A', 4),
(2, 'A', 5),

(3, 'A', 1),
(3, 'A', 2),
(3, 'A', 3),
(3, 'A', 4),
(3, 'A', 5),

(4, 'A', 1),
(4, 'A', 2),
(4, 'A', 3),
(4, 'A', 4),
(4, 'A', 5),

(5, 'A', 1),
(5, 'A', 2),
(5, 'A', 3),
(5, 'A', 4),
(5, 'A', 5);
INSERT INTO showtime
(movie_id, hall_id, screening_date, start_time)
VALUES
(1, 4, CURRENT_DATE + 1, '14:00'),
(2, 1, CURRENT_DATE + 1, '16:00'),
(3, 5, CURRENT_DATE + 1, '18:00'),
(4, 3, CURRENT_DATE + 1, '19:00'),
(5, 2, CURRENT_DATE + 1, '21:00');

CREATE EXTENSION IF NOT EXISTS pgcrypto;

INSERT INTO customer
(first_name, last_name, email, password, role)
VALUES
('Ceyda', 'Uzun', 'ceyda@example.com',
crypt('Cinema123!', gen_salt('bf')), 'customer'),

('Elif', 'Ozturk', 'elif@example.com',
crypt('Cinema123!', gen_salt('bf')), 'customer'),

('Begum', 'Bati', 'begum@example.com',
crypt('Cinema123!', gen_salt('bf')), 'customer'),

('Rana', 'Pehlivan', 'rana@example.com',
crypt('Cinema123!', gen_salt('bf')), 'admin'),

('Sila', 'Ipek', 'sila@example.com',
crypt('Cinema123!', gen_salt('bf')), 'customer'),

('Irem', 'Namli', 'irem@example.com',
crypt('Cinema123!', gen_salt('bf')), 'customer');


INSERT INTO ticket
(customer_id, showtime_id, seat_id, purchase_date, price)
VALUES
(1, 1, 18, CURRENT_TIMESTAMP, 200),
(2, 5, 9, CURRENT_TIMESTAMP, 300),
(3, 3, 25, CURRENT_TIMESTAMP, 450),
(4, 4, 12, CURRENT_TIMESTAMP, 200),
(5, 2, 4, CURRENT_TIMESTAMP, 200),
(6, 2, 2, CURRENT_TIMESTAMP, 200);


INSERT INTO payment
(ticket_id, payment_method, amount_paid, transaction_status)
VALUES
(1, 'Credit Card', 200, 'Completed'),
(2, 'Online Wallet', 300, 'Completed'),
(3, 'Debit Card', 450, 'Completed'),
(4, 'Credit Card', 200, 'Completed'),
(5, 'Debit Card', 200, 'Completed'),
(6, 'Online Wallet', 200, 'Completed');
