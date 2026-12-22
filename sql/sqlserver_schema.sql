-- Optional Microsoft SQL Server schema adaptation; not executed by the demo.
CREATE TABLE dbo.DimTeam (
  TeamId INT PRIMARY KEY,
  Department NVARCHAR(100) NOT NULL,
  Geography NVARCHAR(100) NOT NULL,
  CONSTRAINT UQ_DimTeam UNIQUE(Department, Geography)
);
CREATE TABLE dbo.FactEmployment (
  EmployeeId INT PRIMARY KEY,
  TeamId INT NOT NULL REFERENCES dbo.DimTeam(TeamId),
  HiredOn DATE NOT NULL,
  ExitedOn DATE NULL,
  CONSTRAINT CK_EmploymentDates CHECK(ExitedOn IS NULL OR ExitedOn >= HiredOn)
);
CREATE TABLE dbo.FactApplication (
  ApplicationId INT PRIMARY KEY,
  TeamId INT NOT NULL REFERENCES dbo.DimTeam(TeamId),
  AppliedOn DATE NOT NULL,
  ScreenedOn DATE NULL,
  InterviewedOn DATE NULL,
  OfferedOn DATE NULL,
  AcceptedOn DATE NULL,
  HiredOn DATE NULL
);
CREATE INDEX IX_EmploymentDates ON dbo.FactEmployment(HiredOn, ExitedOn);
CREATE INDEX IX_ApplicationDate ON dbo.FactApplication(AppliedOn);
