# Donation Management System - Technical Plan

## Project Overview

A lightweight web-based donation management system for a small organization.

### Expected Usage

* 5 internal users
* Low traffic
* Donation tracking and management
* Daily, weekly, and monthly reports
* Search and filtering capabilities
* PDF and CSV exports
* Automated backups
* Audit logging

---

# Business Requirements

## User Management

The system shall support:

* User login/logout
* Role-based access control
* User creation and deactivation
* Password management

### Roles

#### Admin

* Full system access
* Manage users
* Manage donations
* View reports
* View audit logs

#### Manager

* Manage donations
* View reports
* Export data

#### Viewer

* Read-only access
* View reports
* Search donations

---

## Donation Management

The system shall allow users to:

* Create donations
* Edit donations
* Delete donations
* View donations
* Search donations
* Export donations

### Donation Fields

| Field          | Type      |
| -------------- | --------- |
| id             | Integer   |
| donor_name     | String    |
| amount         | Decimal   |
| currency       | String    |
| donation_date  | Date      |
| payment_method | String    |
| notes          | Text      |
| created_by     | User      |
| created_at     | Timestamp |
| updated_at     | Timestamp |

---

## Custom Records

The system shall support future custom entities.

### Example Future Uses

* Campaigns
* Beneficiaries
* Events
* Projects
* Expenses

Suggested structure:

| Field       | Type      |
| ----------- | --------- |
| id          | Integer   |
| record_type | String    |
| json_data   | JSON      |
| created_at  | Timestamp |

---

# Search Requirements

Users must be able to search donations by:

* Donor name
* Amount
* Date range
* Payment method
* User who entered the donation

### Example Searches

* Donations from Ahmed
* Donations over 500 EGP
* Donations during June 2026
* Donations entered by Sara

---

# Reporting Requirements

## Daily Report

Generated automatically.

Contains:

* Number of donations
* Total donation amount
* Average donation amount
* Largest donation
* Donation chart

---

## Weekly Report

Generated automatically.

Contains:

* Weekly total
* Comparison with previous week
* Growth percentage
* Top donors
* Donation trend chart

---

## Monthly Report

Generated automatically.

Contains:

* Monthly total
* Growth comparison
* Top donors
* Donation distribution
* Monthly trend chart

---

# Export Requirements

## PDF Export

Reports shall be generated as PDF documents.

Examples:

* Daily Report PDF
* Weekly Report PDF
* Monthly Report PDF

Libraries:

* ReportLab
* Matplotlib

---

## CSV Export

Users shall be able to export donation data.

Example:

Date,Donor,Amount
2026-06-01,Ahmed,500
2026-06-02,Mohamed,1000

---

# Audit Logging

The system shall track all important actions.

## Logged Events

* Create donation
* Update donation
* Delete donation
* Create user
* Login events

Example:

User: Ahmed
Action: Update Donation
Record ID: 152
Timestamp: 2026-06-11 15:20

---

# Technical Architecture

## Infrastructure

Single EC2 Server Architecture

Internet
|
v
Nginx
|
v
Gunicorn
|
v
Pyramid Application
|
v
SQLite Database

Background Services:

* Daily Backup
* Daily Report Generator
* Weekly Report Generator
* Monthly Report Generator

AWS Services:

* EC2
* EBS
* S3

---

# Hosting Platform

AWS EC2

## Selected Instance

t3.micro

### Specifications

| Resource         | Value         |
| ---------------- | ------------- |
| vCPU             | 2             |
| RAM              | 1 GB          |
| Storage          | 20 GB EBS     |
| Operating System | Rocky Linux 9 |

The instance can be upgraded later if needed.

---

# Software Stack

## Operating System

Rocky Linux 9

## Web Server

Nginx

Responsibilities:

* HTTPS
* Reverse proxy
* Static files
* Compression
* Security headers

## Application Server

Gunicorn

Responsibilities:

* Run Pyramid application
* Process management
* Request handling

## Backend Framework

Python Pyramid

Responsibilities:

* Business logic
* Authentication
* Reporting
* Search
* Exports

## Database

SQLite

Database file:

/opt/donation-system/data/donations.db

Benefits:

* Simple
* No database server required
* Minimal RAM usage
* Easy backups

---

# Storage Design

## Application Files

/opt/donation-system/

## Database

/opt/donation-system/data/donations.db

## Reports

/opt/donation-system/reports/

## Backups

/opt/donation-system/backups/

---

# Backup Strategy

## Daily Backup

Schedule:

01:00 AM

Process:

1. SQLite backup
2. Compress backup
3. Upload to S3

Example:

sqlite3 donations.db ".backup backup.db"

gzip backup.db

aws s3 cp backup.db.gz s3://donation-backups/

---

## Retention Policy

### Daily Backups

Keep 30 days

### Weekly Backups

Keep 12 weeks

### Monthly Backups

Keep 24 months

---

# Email Notifications

SMTP-based email delivery.

Possible providers:

* Gmail Workspace
* Microsoft 365
* Organization SMTP server

No AWS SES required.

---

# Security

## HTTPS

Let's Encrypt SSL Certificate

Cost: Free

---

## Firewall Rules

Allow:

22  SSH
80  HTTP
443 HTTPS

Block all other inbound traffic.

---

## Authentication

* Secure password hashing
* Session-based authentication
* Role-based authorization

---

# Monitoring

Monitor:

* CPU usage
* Memory usage
* Disk usage
* Application logs
* Backup success

Suggested tools:

* CloudWatch (optional)
* Cron monitoring
* Linux logs

---

# Estimated Storage Growth

## Database

Expected:

* Less than 100,000 donations
* 10+ years of data

Estimated size:

50 MB - 200 MB

---

## Backup Storage

Expected:

* Less than 10 GB total in S3

---

# Cost Estimation

## Monthly Costs

| Service      | Estimated Cost |
| ------------ | -------------- |
| EC2 t3.micro | $8 - $10       |
| 20 GB EBS    | $1.5 - $2      |
| S3 Backups   | $0.25 - $1     |
| SMTP         | $0             |
| SSL          | $0             |

### Total Monthly Cost

$10 - $13

---

## Annual Costs

| Service | Estimated Cost |
| ------- | -------------- |
| EC2     | $96 - $120     |
| EBS     | $18 - $24      |
| S3      | $3 - $12       |

### Total Annual Cost

$117 - $156

---

# Future Upgrade Path

If usage grows:

## Stage 1

Upgrade EC2:

t3.micro → t3.small

Adds:

* 2 GB RAM
* Better report generation performance

---

## Stage 2

Move SQLite to PostgreSQL.

Benefits:

* Better concurrency
* More advanced analytics

---

## Stage 3

Add separate reporting services and background workers.

---

# Final Decision Summary

Infrastructure:

* AWS EC2

Operating System:

* Rocky Linux 9

Web Server:

* Nginx

Application Server:

* Gunicorn

Backend:

* Python Pyramid

Database:

* SQLite

Backups:

* Daily backups to S3

Email:

* SMTP

Reports:

* Daily
* Weekly
* Monthly

Exports:

* PDF
* CSV

Features:

* Search
* Role-based permissions
* Audit logs

Estimated Cost:

* $10–13/month
* $117–156/year
